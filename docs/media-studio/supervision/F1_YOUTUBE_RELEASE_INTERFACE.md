# F1 offline core: YouTube release and reconciliation (interface for the assigned module)

Assigned on 17 December 2026 to the supervisor, at its offer, as a file-level task with no spend. Written by the
principal. This is a design to build against, not a description of something that exists: no upload has been made, no
YouTube credential is configured, and nothing here authorises a live call.

## Scope and ownership

| | |
|---|---|
| Files the supervisor writes | `skills/earnalism-audiovisual/software/eav/youtube_release.py`, `skills/earnalism-audiovisual/software/tests/test_youtube_release.py` (both new) |
| Delivered as | commits on a branch of its own, cut from the work branch's head; the principal reviews, merges and makes the `.agents/` mirror |
| Not touched by the supervisor | `eav/cli*.py`, `eav/__init__.py`, any other module, the mirror, `docs/media-studio/` state files, workflows, policy and ledger files |
| Not touched by the principal until hand-back | the two files above |
| Network | none. Every test uses a fake transport. No import of a Google client library; standard library only |

## Rules the module must keep

1. **No credential handling.** The caller injects `transport(method, url, headers, body) -> (status, headers, body)`
   and `auth() -> dict` (the headers to add). The module never reads an environment variable, a file of secrets or a
   token, and never puts a header value, a token or an upload-session URL into the ledger, a log line or an exception
   message.
2. **Fail closed.** One exception type, `Refused(ValueError)`, as elsewhere in the toolkit. A malformed, partial or
   unexpected response is a refusal, never a guess.
3. **Private by default.** `privacyStatus` is `"private"` unless the request carries a standing-authorisation record
   (a versioned file reference, its sha256, and the owner's words) that names the channel, the visibility and a period
   that covers the request's date. No such record exists today, so every real request is private.
4. **Only an accepted film.** The request carries `acceptance`: the verdict, the frozen contract's sha256 and the
   film's sha256. `plan` refuses unless the verdict is `ACCEPTED` and the film hash equals the hash of the file to be
   sent.
5. **Never a second insert on doubt.** A crash or timeout between the insert and its response leaves the release in
   `upload_started` with its reservation held; `resume` may continue the same upload session or stop for a person. It
   never starts a new insert for the same `release_key`.
6. **Stated flags.** `containsSyntheticMedia` must be given explicitly as true or false (it is the owner's disclosure
   decision, not a default); `selfDeclaredMadeForKids` is false (adults-only accounts); category, language, title,
   description and tags are checked for length and for empty values.
7. **Quota is a budget.** Each call's quota cost is reserved in the ledger before it is sent, against a daily limit the
   caller supplies; a request that would pass it is refused before any call.

## Functions

| Function | Does |
|---|---|
| `plan(release) -> Plan` | validates the request and returns the ordered calls, their quota cost and a deterministic `release_key` (sha256 over channel id, film sha256 and the canonical metadata). No call is made |
| `execute(plan, ledger_path, transport, auth, *, now, quota_limit) -> Result` | reserves, starts a resumable upload, sends in bounded chunks with bounded retries on 5xx and on 308, records the video id, then verifies |
| `resume(ledger_path, release_key, transport, auth, ...)` | continues from the last ledger state; refuses where rule 5 applies |
| `verify(video_id, expected, transport, auth) -> dict` | one `videos.list` read; asserts privacy, title, duration within a tolerance, the two flags and the processing state; any mismatch is a refusal that leaves the video private |
| `set_thumbnail(...)`, `insert_caption(...)` | separate, idempotent steps keyed on the `release_key` |
| `reconcile(ledger_path) -> dict` | for each release: its state, what is reserved and what is settled, and anything left open |

## Ledger

Append-only JSONL at a path the caller gives (tests use a temporary directory). One row per transition:
`reserved`, `upload_started`, `uploaded`, `verified`, `thumbnail_set`, `caption_inserted`, `reconciled`, `refused`,
`stopped`. Each row: `at` (UTC, from the injected clock), `release_key`, `state`, `quota`, `video_id` where known, and a
short `detail` with no secret. Reading a ledger whose rows are out of order or duplicated is a refusal.

## Tests wanted (fake transport)

Happy path. A 5xx on a chunk is retried without a second insert. A crash after the insert is sent leaves
`upload_started` and `resume` does not insert again. A 308 continues from the range the server reports. A verify that
finds `public` is a refusal. A public request without an authorisation record, and one whose record is out of period,
are refused. A film that is not `ACCEPTED`, or whose hash differs from the file, is refused. No row, message or log
holds a header value or a session URL (a canary token in the fake `auth` must appear nowhere). The quota guard refuses
before any call. Malformed JSON, a missing id and an unexpected status are refusals. Two runs of the same `release_key`
make one video.

## API facts

The quota costs, the resumable-upload protocol, the fields of `status` and the caption and thumbnail endpoints are to
be taken from Google's own documentation as read first-hand by the supervisor, with the page and the date in the
module's docstring. Where a fact could not be read, the code refuses instead of assuming. Nothing in this file states
those facts.

## What stays out of this task

The CLI command, the workflow that would call it, credential set-up (owner action), analytics (F2), scheduling, any
public release, Instagram. Integration is the principal's, after its own review and tests.
