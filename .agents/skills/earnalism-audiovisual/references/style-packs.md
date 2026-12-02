# Style packs and the auto-cast roster fields

Style packs are data files under `references/style-packs/<id>.json` (schema `eav.style-pack/1`). A new genre is a new
file, never code. This page documents what auto-cast reads from the ElevenLabs roster
(`references/voices-elevenlabs.json`, schema `eav.voices/2`). The pack side is validated by `eav/stylepacks.py`.

## Roster fields read by auto-cast (all optional)

Each narrator and each gender slot (`male`, `female`) of a language may carry:

```json
{"traits": {"age": "young|adult|elder", "register": "text"},
 "archetypes": ["word", "..."],
 "rights": {"basis": "text", "licence": "text", "consent": "text", "recorded_by": "text"}}
```

- `eleven._roster` checks the types when a field is present and accepts a roster without them.
- There is no `child` voice: a child character (`age: child` in `specs/cast.json`) takes a `young` voice.
- `rights` is a fact the owner or root records for each voice (the licence and consent basis under the ElevenLabs
  plan). **A voice without a complete `rights` note is never proposed.** A character voice also needs `traits.age`.
  The lane never invents these values.
- `archetypes` are matched, word by word, with the style pack's `voices.narrator.<lang>` and `voices.roles.<role>`.
- If no roster voice qualifies for a speaker, the proposal says `no qualifying voice: <what is missing>` for that
  speaker, is `complete: false`, and the cast step waits.

## Characters in `specs/cast.json`

A character may carry `age` (`child|young|adult|elder`, default `adult`) and `role` (a key of the pack's
`voices.roles`). Both are read as data; `cast.validate` ignores extra keys.

## The proposal

`eav/autocast.py` writes nothing. `propose(root, langs, pack)` returns an `eav.cast-proposal/1` document, status
`proposal`, decision `null`, bound to the roster, cast, style pack and plan sha256. The owner confirms it (one
`make-confirm`); only then does `eleven.assign_voices(root, confirmed=...)` write `specs/cast-voices.json`, once.
