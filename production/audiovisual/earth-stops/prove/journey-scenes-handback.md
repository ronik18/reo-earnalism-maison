# Hand-back: journey and scenes of the Earth-stops contract (paper only)

Edited: `contract-v1.json`, keys `journey` (9 strings) and `scenes` (15 entries) only. Nothing has been rendered, recorded or reviewed; these are intended checks, not results.

Scene ids and shot ranges (manifest v4): es01 shots 01-02 hook; es02 03-04 the question; es03 05-14 case one; es04 15-19 case two; es05 20 case three opens; es06 21-28 the sky, day and year; es07 29-32 how hot and cold; es08 33-35 weather; es09 36-42 magnetic field; es10 43-48 sea and Moon; es11 49-50 satellites; es12 51-52 could anything do this; es13 53-58 the answer; es14 59-63 the real Earth today; es15 64-65 ending and end card.

Validator: `journey` must be a list of strings; `scenes` must be a list of objects, each with a non-empty `scene` id (free text, unique), and `must_show` and `must_not_show` as lists of strings. No id pattern or length limit. Note: the validator does not check the `expectation` key; it is present in every entry for the format.

Not turned into checkable items: the sound (narration pauses, silence, no invented space sound) is only partly in the plan's per-shot table, so sound checks are not in the scenes; hard-to-judge qualities (reference quality R01 to R06, flicker, legibility at phone size) are left to the requirements, not repeated per scene; the shot plan does not say what the hatched polar caps look like beyond the labels.
