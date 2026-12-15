# Series design: "Bharat at the Crossroads" as the first eav-built series (draft for owner approval, 6 Dec 2026)

Status: APPROVED by the owner on 6 Dec 2026 (section 9 decisions stay open). Nothing in this document is built, priced, scheduled or published. Calls marked **[my call]** are the
author's proposals, not the owner's decisions. Calls marked **[owner]** are the owner's own and stay open until answered.

Terms (clarified when the plan was written, 6 Dec 2026): in this document an **episode** is one chapter film, an eav
`film-NN`. eav's own `episodes` command cuts 3-5 minute parts inside a film; that gate is unchanged. The plan is
`docs/superpowers/plans/2026-12-06-eav-series-bharat-at-the-crossroads.md`, which also records its rulings (R-1 to R-8).
The claims ledger (6.3) sits beside the existing `series` adapter, which already requires a cited paragraph and a reviewer
fact-check for the narration; the ledger covers the on-screen facts that adapter does not.

## 1. Intent and why

The owner wants the eav skill to turn the manuscript *Bharat at the Crossroads* (Ronik Basak / Reo Enterprise, original
work, commercial use allowed per `source-rights.md`; 16 chapters, about 34,700 words, one prime minister per chapter from
Nehru to Modi, each chapter 1.4k-2.4k words, about 10-16 minutes narrated) into a cinematic series, **one chapter per
episode**, built by the skill with its own feedback loop, then to turn viewers into lifelong subscribers.
The first series is also the proof that eav can run a series without bespoke hand-work.

Owner decisions already made (6 Dec 2026): approach **B, demand-led, pilot first**; **documentary craft, no invented
faces** for the leaders; English first, Bengali after; the loop must finish before the scene-1 pilot work continues.

## 2. Goals, non-goals, anti-goals

Goals
- G1. A repeatable `series` path in eav: manuscript -> chapters -> 16 films -> season plan -> packaging -> release pack.
- G2. A pilot episode built end to end by the skill, then released in demand order with a measured feedback loop.
- G3. Retention-first craft (cold open, promise, re-hooks, open loops, a next-episode pointer, recurring motifs) that
  stays truthful. Every claim on screen traces to the book.
- G4. Learning: owner-provided YouTube Studio exports feed `analytics`, then the evolve loop updates retention and
  packaging templates; each episode starts from the previous episode's lessons.

Non-goals
- No publishing, scheduling, posting, comment replies or account changes by the skill (owner-only, existing rule).
- No customer-facing Earnalism changes (subscription, paywall, reader) in this series work.
- No new model providers, no new paid plans.

Anti-goals (a failure even if it technically works)
- A face on screen that is, or could be read as, a real person's likeness; any invented dialogue or private scene.
- A figure, date or quote on screen that the book does not carry.
- Manipulative packaging: false cliffhangers, misleading titles or thumbnails, fabricated urgency, rage-bait framing of a
  living politician. Retention comes from stakes, curiosity and craft, not from deception.
- A promise or forecast of revenue or subscriber numbers. Targets below are hypotheses to be calibrated.

## 3. Constraints (binding)

- AGENTS.md: approved design baseline binding; adults only; six active regions for publication (IN, US, GB, SG, PH, TH);
  nothing published or charged without the owner; owner-only actions stay owner-only (`episodes --approve`,
  `packaging-pick`, `review`, `make-quote`, `make-confirm`, `--override-fail`, rights and clearance).
- Autonomy (5 Dec 2026): root decides paper edits and tooling and logs each in `decisions.jsonl`; learns via
  `references/autonomy.md` and `lessons.md`.
- Spend: Modal GPU only through the modal-jobs workflow within US$10 per title and US$42.50 per month. **[owner]** whether
  "per title" means per episode or for the whole series (see section 9). ElevenLabs narration and vidIQ credits are
  allowance spend and need the owner's confirmation per `film-estimate --record`.
- The free-stack rule and R12 (at most 1 Wan shot per scene) forbid hosted video models (vidIQ MiniMax and others).
  Using them is a deviation; it is covered by the separate model-routing design (not yet written) and needs approval.
- `SKILL.md` stays under 260 lines; skill files are mirrored under `.agents/`; no title literals in eav code; style
  packs are data files, never code (`references/style-packs.md`).

## 4. Evidence (vidIQ research, 6 Dec 2026; 4 calls, 20 credits; thin evidence, not proof)

- Over-performing long-form in this space is the **35-90 minute leader or war documentary** (for example a Pakistani war
  film with 226K views on 164K subscribers, Begin and Sharon films of 150K and 59K views). Small-channel breakout scores
  are inflated by tiny baselines.
- The Indian political-history channels returned are tiny (mostly under 5K subscribers). No polished consistent series
  on "Indian prime ministers at moments of force" was found. The gap is plausible, not proven.
- Search demand sits on **events and eras, not on "prime ministers"**: "indian history" about 713K monthly searches
  (77% India); "modern indian history" about 52K and falling; "first prime minister of india" about 6.7K and rising;
  "indian prime ministers" phrases under 750. So titles lead with the event, the prime minister is the second hook.
- vidIQ cannot measure Bengali demand; Hindi shows strong demand in the same space. Language order beyond English is **[owner]**.

## 5. Approaches considered

| | Description | Trade-off |
|---|---|---|
| A. Full season, chronological | build all 16, release together | best binge, but the most spend before any audience signal |
| **B. Demand-led, pilot first (chosen)** | one flagship episode end to end, release, learn, then release in demand order | signal after about 1/16 of the cost; the loop learns from real data; first weeks look less tidy |
| C. Shorts first | two Shorts per chapter, films later | cheapest and fastest discovery, but the film is what earns subscribers |

## 6. Design

6.1 Series record **[my call]**. One title record for the book. The front matter (author's note, sources, timeline) is
not an episode; its sources and timeline feed the claims ledger. Each of the 16 chapters is one film/episode (`plan`
already opens a scene at each chapter heading; `episodes --plan` and `season` already number episodes and plan
playlists, a weekly slot per language and two Shorts per episode). A short series trailer is episode 0, built last.

6.2 Documentary craft as a **style pack plus gates, not new code** **[my call]**. A new pack file (`political-history-
documentary`, id by file stem) extends the shipped `history` pack: allowed shot kinds are maps with animated routes,
period-style documents and papers, objects (a rifle, a wireless set, a briefcase), architecture and landscapes, hands
and backs of heads at distance, silhouettes, instruments, timelines and number overlays. Not allowed: faces, lookalikes,
crowds with readable faces, invented archival "footage". Reconstructed scenes are labelled as reconstructions on screen.
Enforcement uses what exists: the `facegate` on every generated still and clip (here the rule is "no face found"),
the lookbook check, the shot score and the owner's pick. A lint on the shot plan rejects a shot whose description asks
for a face or a named person's likeness.

6.3 Claims ledger (new, small) **[my call]**. Per episode, `claims.json` maps each on-screen date, number, quotation and
map label to the exact sentence of the manuscript. A gate fails a film with any on-screen fact absent from the ledger.
Contested figures keep the book's own graded wording ("reported", "claimed", "according to"). The skill never adds a
fact the book does not carry.

6.4 Retention design per episode (builds on `references/growth-engine.md`: cold open by 15 s, stated promise by 50 s,
re-hook within every 180 s, next-episode pointer). Series-level devices **[my call]**: the chapter's own opening scene is
the cold open; a recurring "decision clock" motif that counts the hours or days before each decision; a "war room" table
shot as the series anchor; a persistent through-line map (China, Pakistan, the bomb, Kashmir, the economy) that fills in
across episodes and pays off callbacks; every episode ends on an open loop that names the next crossroad truthfully.
Chapter-end lines already in the book are candidates for the closing line.

6.5 Packaging. Event-first title candidates and thumbnails per `vidiq-packaging-studio`, scored by the packaging
protocol; the **owner picks** (`packaging-pick`). No clickbait; the title and thumbnail must be true to the episode.

6.6 Release order (approach B) **[my call]**. Pilot: **Chapter 14** (Vajpayee: Pokhran, the Lahore bus, Kargil): the
most search-relevant events and rich documentary visuals (maps, a test site, a bus route, a mountain). Then, in order of
measured demand and pilot learning: 3 (1971), 1 (1962), 15 (26/11), 16 (Galwan, Balakot), and the rest. The chronological
playlist grows as episodes land and stays the binge path. This order is a starting hypothesis the analytics loop revises.

6.7 Feedback loop. After each release the owner exports Studio CSVs; `analytics` reads them (vanity fingerprints, noise
caution under 10 videos, one keep / repackage / stop decision); `retention` marks drop points; root writes lessons
(`lessons.md`), and the evolve loop proposes bounded template changes under the existing bounds. Pilot success is a
hypothesis set to calibrate, not a promise: for example first-30-second retention, average percentage viewed and
end-screen click-through against the channel's own later episodes.

6.8 Cost shape. The scene-1 pilot showed hosted image-to-video at about 6.5 vidIQ credits per second of film. A 15-minute
episode all hosted would cost about 5,900 credits, roughly a whole month of the Max allowance. **Tiered routing is
therefore required**: glides and ambient motion for maps, documents and establishing shots; hosted or Wan clips only for
hero beats (about 10-15% of shots, about 600-900 credits an episode). The exact price comes from `film-estimate`.

6.9 Sensitivity and platform. The book covers Kashmir, 1984, the Emergency, communal violence and living leaders. The
skill adds a sensitivity checklist to each episode's review pack (wording as in the book; contested claims flagged; no
partisan framing); the owner's `review` stays the gate. Platform synthetic-media disclosure is the owner's step at upload.

## 7. Dependencies and order of work

1. Finish the eav evolution loop (Task 12 fixes, Task 13 docs, final whole-branch review). **Build of this series starts
   only after that, and after the owner approves this document.**
2. Model-routing design (separate document) approved, or the pilot runs on the existing free stack only.
3. Plan: style pack, shot-plan lint, claims ledger and gate, series scaffolding and release order, the pilot episode,
   then the analytics-to-evolve link. Tasks are written by `writing-plans` after approval.

## 8. What is left to the builder

Pack contents, exact lint rules, claims ledger schema and gate wiring, the season-plan input for the 16 episodes, the
pilot's shot plan and narration, thumbnails, the estimate, and all tests. Builder must obey the mirrors, title-literal
and 260-line rules and must not spend or publish.

## 9. Owner decisions (answered 6 Dec 2026, in the owner's words where quoted)

1. US$10 cap: **"Per film."** Each chapter film has its own US$10 Modal cap; the series total is the sum.
2. Hosted-model routing and the monthly vidIQ credit budget: **"Nothing decided yet. Go with the need. Suggest me the
   numbers."** Root proposed 900 vidIQ credits per film and 3,600 per month; **the owner approved both figures
   (7 Dec 2026).** They are caps, not targets: tiered routing (6.8) stays required, and hosted clips are for hero beats
   only. Any figure past either cap, or a new provider or plan, goes back to the owner.
3. Narration: **"cost as per the need"; "a voice perfectly suited for a documentary film."** Voice not yet chosen; the
   shipped English roster has one narrator (a gentle bedtime storyteller), so a documentary voice must be auditioned.
4. Languages: **"english only."** The Bengali and Hindi follow-ups are dropped from this series for now.
5. Subscription: **"lives in all 6 allowed territories"** (IN, US, GB, SG, PH, TH).
6. Manuscript: **"It is final. Avoid confusion from book.json."** The text is final; `book.json`'s draft status is not
   a reason to wait.
7. Legal read: **"It can go together if does not incur more cost. Otherwise, later."** The sensitivity checklist and a
   wording audit against the book run with the pilot's release pack at no cost; any paid legal review waits.
