# Quoting a patriotic tune in a score (compose.py `tune`)

The local VCSL composer can play a quoted melody instead of the seed motif. It plays our own synthesis from the CC0
VCSL piano and harp samples, never a recording. A scene's arc entry may carry:

```json
"tune": {"id": "...", "title": "...", "tonic": "D", "mode": "mixolydian", "tempo_bpm": 66,
         "notes": [[0, 1], [2, 1], [null, 1], [7, 2]],
         "source": "the two notation sources it was transcribed from, and where they disagree",
         "pd_basis": "why the composition is free to use in IN, US, GB, SG, PH and TH"}
```

`notes` are [semitones above the tonic (null = rest), beats]. The solo stem plays the tune; the phrase stem plays its
last quarter an octave lower and twice as slow; the drone is unchanged. The scene's palette tonic must equal the tune's.
`id`, `title`, `source` and `pd_basis` are required and written to licences.json; a tune without them is refused.
**A melody is never written from memory and called the song.**

## Verdicts for the songs the owner named (10 Dec 2026; web search only, primary sources not reachable from this
## session, so these are leads to confirm, not legal advice)

| song | words | tune | verdict |
|---|---|---|---|
| Vande Mataram | Bankim (d. 1894), public domain | disputed: Tagore sang it in 1896; one source says the original tune is lost; a Desh notation printed in *Balak* is reported to differ from the tune sung for the last seven decades; the film tune most people know is Hemant Kumar's 1952 *Anandamath* setting (d. 1989, in copyright) | **not used yet.** Needs the *Balak* / Tagore notation from a primary source, not the Hemant Kumar tune or any arrangement |
| Utho go Bharatalakkhi | Atulprasad Sen (d. 1934) | his own; life + 60 ended in India in 1994, so free there; also free under life + 70 in GB | **not used yet.** Free to use, but no notation was reachable |
| Sare Jahan Se Achha | Iqbal (d. 1938), public domain | the tune everyone sings is Ravi Shankar's (1945; d. 2012), in copyright; the slower earlier tune is undocumented | **excluded.** Do not use Ravi Shankar's tune |
| Jana Gana Mana | Tagore (d. 1941), public domain | public domain | **held for the owner.** The Supreme Court's 30 Nov 2016 interim directions said the anthem must not be commercially exploited or dramatised; I could not confirm what survives of that after the 9 Jan 2018 judgment. Not in the arc unless the owner says yes |

Unverified from a primary source: a May 2026 report of a Supreme Court direction on the anthem in cinemas, and a 2026
amendment to the Prevention of Insults to National Honour Act protecting Vande Mataram. Check both before any use of
either song.

## Generated acoustic route (owner, 10 Dec 2026)

Copyright is in the TUNE, not the performer or the synthesiser: a generated rendition of Ravi Shankar's Sare Jahan Se
tune or Hemant Kumar's Vande Mataram still copies that tune. A generated score therefore asks for ORIGINAL instrumentals
in the idiom (tenor saxophone lead, acoustic guitar, harmonium or strings, soft tabla; raga-Desh-like, patriotic,
reflective; no vocals) and never names a song, artist or film in a prompt. A quoted tune still needs a verified
public-domain notation (the `tune` field above).
