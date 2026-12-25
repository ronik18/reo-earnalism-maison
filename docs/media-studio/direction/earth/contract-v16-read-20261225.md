# Earth contract version 16: independent read of the draft (25 December 2026)

Reviewer: an AI model (Claude Sonnet 5.6) working as a subagent that did not write the draft; not a person, not a lawyer, not the owner.

**Verdict: FIX FIRST**

Compared `prove/contract-v15.json` (frozen) with `prove/contract-v16.json` (draft) as parsed JSON. No file but this note was written, and `prove-freeze` was not run.

## Differing paths (all of them)
1. `$.version`: 15 to 16.
2. `$.budget.iterations_max`: 5 to 6.
3. `$.requirements[41].threshold` (R-G1): "at most five revisions after v1 (iterations_max 5)" becomes "at most six revisions after v1 (iterations_max 6), the sixth being version 7 only and no further one". The rest of the sentence is unchanged.
4. `$.supersedes.version`: 14 to 15.
5. `$.supersedes.sha256`: now `da28130a…a43b` (see the fix below).
6. `$.supersedes.reason`: now says one more revision, version 7 only, no other change.
7. `$.supersedes.at`: new time.
8. `$.frozen`: absent from the draft, as expected. Top-level key order also differs, which changes nothing.

No other requirement, threshold, scorecard, pass mark, gate, scene, rejection criterion or money figure differs, and neither draft nor v15 lists an open hold.

## Must fix before freezing
- `supersedes.sha256` is the sha256 of the v15 **file's bytes**. It must be v15's **frozen** sha256, `bc7f7ad4fe4fdb1b52a1bafb1cf7ea4636cc6da4f6adaad2418b04ba08f57b9f`.
- As drafted, `freeze()` in `eav/prove.py` would refuse with "contract v15 changed after it was frozen". v15 has not changed: its computed hash equals its frozen hash and `check_frozen` returns nothing.
- Change that one value only, then re-read it.

## Revisions already registered
`prove/versions.json` holds v1 to v6, so five revisions after v1 are used. A limit of six leaves exactly one, version 7.

## Reading of the new wording
- It cannot fairly be read to allow more than one further revision: it names version 7 and adds "no further one".
- It allows no new spending: "none of them with a new paid or metered call" stands, and the other budget figures are unchanged. Unused headroom in those figures is not authority to use it.
- It lowers no bar. The one relaxation is the revision count. The tool lists it twice (R-G1 threshold and `iterations_max`) and will ask for the owner's own words to freeze it.

## Notes, not blocking
- The limit is applied by the verdict, not at registration: a v8 could be registered but would not be shown within budget.
- The count is of registered versions, as before; this draft does not change how unregistered builds are treated.

## Condition
This read is not the owner's approval, which has not been given. Once the value above is fixed, the draft may be frozen only on the owner's approval in their own words.

After this read, `supersedes.sha256` was set to the frozen hash of version 15 (bc7f7ad4…). Nothing else changed.
