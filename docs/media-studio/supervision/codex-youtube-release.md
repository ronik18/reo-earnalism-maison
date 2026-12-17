# F1 offline private-upload core — independent implementation handoff

Scope: new `eav/youtube_release.py` and `tests/test_youtube_release.py`, plus byte-identical skill mirrors. No shared CLI, scheduler, provider configuration or canonical state file is changed. The primary implementation owner accepted this disjoint offline assignment. This design is for review, not an activation decision.

## Interface and existing architecture

`PrivateUploadPlan` binds a release, channel, exact already-verified media SHA256, title/description/category, audience decision and synthetic-media decision. The operation key is channel plus media hash: changing a release label or metadata cannot silently insert the same media a second time. Different metadata on an existing operation refuses; future metadata changes must update its existing video through a separately reviewed path.

`PrivateUploader(journal, transport, timeout=60, max_attempts=1)` exposes:

- `run(plan)`: one private insertion attempt for a new or provably unsent operation; repeated/concurrent calls reuse persisted state.
- `refresh(plan)`: inspect the bound video ID, private status, destination channel and processing result; only a remotely processed/succeeded private video becomes VERIFIED.
- `reconcile(plan)`: read/recover the SAME ambiguous resumable operation; never insert or search for a guessed matching upload.

The `Journal` protocol belongs to E1's existing durable state work (AD-6/AD-12). `locked(key)` must provide cross-worker exclusivity and `write` must durably commit before returning. A missing/lost store cannot be treated as an empty fresh one after prior uploads. The owner of E1 must implement anchored state, locking/CAS and recovery; there is deliberately no second production database or local-file implementation here. The tests' store is an in-memory fake: concurrency and restart-state behaviour are contract tests, not proof of distributed durable execution.

The `Transport` protocol is also unwired. Its adapter must verify the authenticated channel, load exact content-addressed media, enforce timeout, use the official resumable protocol and keep the resumable session URI in existing secure private custody. No URI, OAuth credential or raw provider response enters this journal. `recover(plan)` may only return the result bound to that exact operation/session; filename/title search is insufficient. If recovery cannot prove the binding, return None and retain UNCERTAIN. HTTP resumable-session handling, secure session custody and real crash recovery are not implemented by this patch.

## Duplicate and safety behaviour

SENDING is durably recorded before insertion. An exception or interrupted execution after dispatch stays UNCERTAIN/SENDING; automatic insertion retry is forbidden. If a response arrives but its next journal write fails, the durable SENDING record still blocks another insert. Only a transport-raised `NotSent` that proves nothing was dispatched permits another attempt, and the explicit limit is at most three. Default is one. Each method makes at most one transport operation of its kind and contains no polling loop.

Every insertion request explicitly includes `status.privacyStatus=private`, the `status` response part, and `notifySubscribers=false`. It includes no publication time. Audience and synthetic-media decisions are explicit caller inputs. Channel ID is output-only in `snippet`; the OAuth channel is checked before insertion and the returned and remotely fetched identities are checked afterwards. Missing/malformed/private-mismatched receipts HOLD. No automated deletion, privacy mutation, scheduling or publication exists. Refresh failure invalidates stale current-verification status without another insert.

No HTTP implementation, credential access, environment read, live upload, owner-consent bypass or new paid call exists in this module. A future transport connection remains blocked by the existing account/rights/acceptance/owner-authority gates. Tests cannot satisfy those gates.

## Official source checks, 17 December 2026

- [videos.insert](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert): media required; omitted privacy defaults public; body parts must appear in `part`; notification default is true. The core supplies explicit private metadata and suppresses notifications.
- [Video resource](https://developers.google.com/youtube/data/reference/rest/v3/videos): `snippet.channelId` is output-only; processing and upload status are separate. The core checks both at verification.
- [videos.list](https://developers.google.com/youtube/data/reference/rest/v3/videos/list): private videos and processingDetails need appropriate OAuth; missing/inaccessible IDs can be omitted. No empty response is accepted.
- [Resumable protocol](https://developers.google.com/youtube/data/guides/using_resumable_upload_protocol): preserve/recover a single session after interruption. Transport implementation remains a separate acceptance step; this patch does not claim a real resumable upload.

The endpoint documentation was opened first-hand. No authenticated YouTube request was sent.

## Acceptance boundary

Offline tests cover explicit privacy, missing or wrong channel, duplicate/relabelled requests, concurrent requests, timeout ambiguity, interrupted process, storage failure before/after dispatch, bounded proven-unsent retries, malformed receipts, processing failure/pending status and read-only reconciliation. Mirror identity is tested separately.

Still open for F1: independent code review; real durable E1 journal/lock; OAuth/approved destination; production resumable transport and exact artifact binding; live private-upload and interrupted-recovery proof; captions, thumbnails/metadata updates, quota handling, scheduling and remote duplicate reconciliation. No F1-complete or publication-ready claim is made.
