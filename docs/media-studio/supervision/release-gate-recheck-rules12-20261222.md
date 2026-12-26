# Release gate rules 12: narrow independent re-check

Reviewed at commit 2f4d5682: releasegate.py sha256 3fb64034…5b2a, publication_contract.py ab39a5de…95c4. Compared with rules 11 (33e2407c). Read only; every probe ran on a scratch copy. Each gate probe changes one thing in the suite's all-PASS fixture. Nothing here is legal advice or a clearance.

## Verdict: FIX FIRST

There is no P1. There are three P2 findings, and two of them share one small fix. The ledger binding asked for in RC11-01 works.

## The rules 11 findings

| Finding | State | Probes |
|---|---|---|
| RC11-01 capture bound by folder only | CLOSED as specified | HOLD: unbound; path only; sha256 only; no source_url; no read date; file changed after binding; path case differs; a compliance/ file bound by a row; same bytes also cited from compliance/. Bound control: PASS. The exemption itself still launders (RC12-03), and the binding is loose (RC12-05). |
| RC11-02 joined words | PARTLY | My camelCase and digit probes hold. The all-caps join still passes (RC12-02), and the new splitting lets through text that rules 11 held (RC12-01). |
| RC11-03 owner and @repo sources | CLOSED | A real owner file cited by @repo path and bound by a row: HOLD. The same file under the @repo compliance folder and bound: HOLD. |
| RC11-04 bare "due" | CLOSED as I specified | The honest sentences pass and the six phrases hold. My own phrase list was too short (RC12-04). |
| RC11-05 non-ISO territory | CLOSED, one naming gap | See RC12-06. |
| RC11-06 test names and controls | CLOSED | The known-schema PASS control is present, and the quotation fixtures use bound captures. |

## New findings

### RC12-01 (P2, regression): splitting replaced the old reading instead of adding to it

`_phrase_in` and the word-stem check now read only the split tokens. A word broken by its own capitals no longer matches. Rules 11 held each of these; rules 12 does not:

- **Hedges:** "DRAFTv2", "PENDINGreview", "EXPECTed", "PROVISIONALok", "unConfirmed", "UnVerified", "unCleared", "preLiminary", "pEnding".
- **Negative words:** "HoLD", "hOLD". In an asset row's notes, "Status HoLD.", "BloCKED by licensor" and "REJECTed" all PASS; "HOLD" still holds.

Gate probes that PASS:

- ownership basis "Cleared; clearance DRAFTv2.", "cleared PENDINGreview" and "cleared, HoLD"
- cited JSON `{"DRAFTv2": true}` and `{"note": "clearance DRAFTv2"}`
- basis "clearance DRAFTv2" on an asset_rights record and on a music commercial_authorization record

"DRAFTv2" is ordinary honest labelling, not evasion.

**Fix:** match against the union of three readings:

1. the unsplit tokens (as in rules 11)
2. the present split
3. a split after a run of two or more capitals, before the lower-case letters

I tried this union on 15 of the failing strings and 7 honest ones ("HTTPResponse", "sha256", "ISSphoto", "GIFs" and similar). It caught all 15 and held none of the 7. I did not run it through the suite.

### RC12-02 (P2): the stated all-caps residual reaches a PASS on material rights rows

"cleared SUBJECTtoCounsel" PASSes as the basis of:

- the ownership record
- the asset_rights record of the NASA map row
- the commercial_authorization record of the music row

It also PASSes as a cited JSON key. The plain "cleared subject to counsel" holds on both the asset_rights and the music record. "IFapproved", "UNTILsigned" and "ONCEcleared" are missed by the scan in the same way.

**Fix:** reading 3 above closes it, so it does not need to stay a residual.

### RC12-03 (P2, older than rules 12; I missed it in earlier rounds): a fragment of a genuine licence launders the reviewer's own hedge

A quotation of 8 characters is enough, and it is removed everywhere: from the basis and from every other cited file.

| Probe | Result |
|---|---|
| MIT licence text, properly bound. Quotation "subject to". Basis "Cleared, subject to counsel's confirmation." plus the reviewer's own memo saying the same | PASS |
| The same basis and quotation on the asset_rights record of the NASA map row (no memo) | PASS |
| A bound page, plus a separate reviewer memo containing the same phrase | PASS |

No false file is needed. Ledger binding cannot stop this, because the source is genuine. On the real title the exposure today is small: only one bound capture sits in a source folder, and it contains no "subject to".

**Fix:**

- In the basis, exempt a quotation only where it stands inside quotation marks.
- In cited files, exempt it only in the file its sha256 names.
- Require a minimum of about five words, so that a bare hedge cannot be a quotation.

### RC12-04 (P3): future and unpaid "due" wording passes

- **PASS at the gate:** basis "Cleared; licence fee due before release."; cited JSON `{"signOffDue": "2026-12-30"}`.
- **Not read as hedges:** "payment due", "sign-off due Friday", "due: counsel sign-off", "due in January", "due for review", "due to counsel", "becomes due".
- **Still hold:** "falls due" and "subject to dues".

Rules 11 held most of these. The gap comes from the list I proposed. **Fix:** add "fee due", "payment due", "sign off due", "due before", "due in", "due for", "becomes due" and "overdue". Leave "due to" out, because honest credits use it.

### RC12-05 (P3): the binding accepts implausible captures

- A source_url of "https://x" or "http://localhost/x", and a fetched_at in 2099, all PASS.
- A title-local text holding the owner's sentence, bound with the address of a repository page, also counts as a source: PASS. The full real owner file held only because its other text trips the scan.

An author who invents a ledger row is the declared one-author limit. **Fix:** require a dotted public host, refuse a read time later than the decision time, and refuse the project's own repository as a source host.

### RC12-06 (P3): some malformed territories hold without a useful reason

- `[["IN"]]` and `[{"a": 1}]` raise a TypeError inside the new naming code. It is caught, so every gate HOLDs with "malformed publication evidence", and the named reason is lost.
- `["IN","IN"]`, `"IN"` and `{"IN": 1}` hold without a territory reason.

**Fix:** build the list with `repr` instead of a set, and name duplicates.

### RC12-07 (P3, older): joins by invisible or look-alike characters

"subject" + zero-width space + "to counsel" is read as "subjectto", and "subject" + Cyrillic "To" + "Counsel" is not split (PASS at the gate). Both are deliberate evasion. **Fix:** also read format characters as spaces, and map look-alikes before splitting.

## What held

- **Territories:** "XK", "UK", "IND", lower case, trailing space or newline, full-width letters, a Cyrillic look-alike, a zero-width suffix, `None` and a number all hold with the ISO reason, as a destination and as a rights scope.
- **Mutation fuzz of the gate layer:** 2192 runs, 0 exceptions.
- **Real title, in memory, nothing written:** all 11 gates HOLD, with no record relied on.
- **Focused tests:** 287 tests in the three files, 641 subtests. 286 passed in the scratch copy. The other one reads the real title, which the scratch copy does not hold; it passed when run against the repository.

## Were earlier tests weakened?

No material weakening. test_releasegate.py is unchanged since rules 10. In the other two files:

- The rules number and the hedge count changed, as expected. The "due" sentences changed sides, as RC11-04 asked.
- The owner-file test was replaced by its opposite, as RC11-03 asked.
- Quotation fixtures now go through a ledger row, which is stricter.
- One small loss: the path table no longer has the nested-folder case (rights/licences/sub/). A nested bound file is still accepted by the code.
- Gap: no test asserts that what rules 11 held still holds after splitting. That is how RC12-01 got through.

## Not assessed

- Whether the proposed union changes any result in the full suite or on the real title.
- The rest of the software test folder, by instruction.
- The one-author limit, which is declared and is not a finding. A gate PASS is necessary and never sufficient.
