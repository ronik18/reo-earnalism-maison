# Thakurda ambience and foley library

These 39 files are original numpy synthesis written for this film (generator: `synth_sfx.py`, deterministic, fixed seed per file, no samples, no recordings, no downloads) and are dedicated to the public domain under CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). Format: WAV, 48 kHz, stereo, 16-bit PCM, peak at most -3 dBFS, a -70 dBFS noise floor, 10 ms fades on one-shots; beds are exactly 95.0 s and unfaded. Levels are authored relative to each other for quiet use under narration, not loudness-matched. Rerun `python3 synth_sfx.py` to regenerate byte-identical files.

## Files and methods

- `lane-ambience.wav` (lane ambience): air and gusted leaf-rustle noise, wordless formant-syllable voices far off, hen clucks, one slow cart pass (rumble, grit, axle creak)
- `lamp-flame.wav` (lamp flame): low flickering band noise with slow flicker modulation, faint air hiss, sparse soft pops and crackles
- `day-room-tone.wav` (day room tone): very low pink-noise hush with slow breathing, faint outside sparrow chips through a small room, rare house ticks
- `noon-hush-distant-crow-cicada.wav` (noon hush (distant crow, cicada)): amplitude-pulsed 4-8 kHz noise cicada layers with slow swell, heat hiss, two bouts of far reverberant crow caws
- `rain-and-wind.wav` (rain and wind): dense band-noise rain wash plus impulse grit, roof drone, tile pings, gutter plinks, slow gusting low-passed wind
- `soft-sobbing.wav` (soft sobbing): breathy formant-vowel sobs with inhale catches, falling pitch and shaky exhales in irregular groups, quiet room
- `crowd-murmur.wav` (crowd murmur): about 900 overlapping wordless formant-syllable phrases of mixed voices plus 300-2800 Hz babble noise, courtyard room
- `distant-morning-birds-quiet-lane.wav` (distant morning birds, quiet lane): far whistles, koel-like rising calls, trills and twitters low-passed and reverberated over a hushed air bed
- `night-crickets.wav` (night crickets): 16 gated 4.1-5.3 kHz pulse-chirp crickets with differing rates, slow on/off swells, quiet night air
- `low-mens-chuckles.wav` (low men's chuckles): sparse low breathy voiced ha-ha bursts (formant-filtered sawtooth, 105-140 Hz) in a small room
- `pigeons-cooing.wav` (pigeons cooing): three pigeons with rolling three-note harmonic coos in a small room, occasional wing flutters
- `sparrow-chirping.wav` (sparrow chirping): five sparrows' irregular clusters of short harmonic chips with noise, panned apart
- `light-rain-drip.wav` (light rain drip): sparse irregular pitched plinks with a quick upward sweep over a thin high rain hiss
- `water-lapping.wav` (water lapping): irregular swell-and-fall low-passed noise laps, soft wash, occasional rising-sine plops
- `hookah-bubbling.wav` (hookah bubbling): rising-sine bubbles, burbling gurgle noise and a soft inhale hiss during draws every 12-19 s
- `coins-clinking.wav` (coins clinking): seven coin hits, each four inharmonic decaying partials plus a click
- `footsteps-on-brick.wav` (footsteps on brick): seven sandal steps: sine thud, heel click, scuff noise and a faint brick ping
- `brass-balance-creak.wav` (brass balance creak): stick-slip friction impulses into four brass resonances, two swings, soft pings as the pan settles
- `horse-stamp-and-harness.wav` (horse stamp and harness): two hoof thuds (sine drop plus filtered noise) each followed by small inharmonic harness bells
- `temple-bell.wav` (temple bell): ten inharmonic bronze partials with detuned beating pairs and different decays, strike click, hall tail
- `cloth-tearing.wav` (cloth tearing): rate-modulated impulse train band-passed at 1.4-6.8 kHz (jagged ripping) plus fibre noise
- `shehnai.wav` (shehnai): additive reed tone (two detuned voices, 40 harmonics, 1.4/2.6 kHz nasal formants), vibrato and meend phrase D4-A4, hall
- `lamps-catching.wav` (lamps catching): four soft low-passed noise flares with a sub thump, each settling to a faint flame hiss
- `silver-threads-falling.wav` (silver threads falling): 110 high two-partial pings 3-9.5 kHz, dense early and thinning, in a bright room
- `lamp-snuffed.wav` (lamp snuffed): breath puff (band noise) then a decaying high hiss and fizzle crackle
- `cloth-flap.wav` (cloth flap): whoosh swell then three decaying band-noise flaps with snap and thump
- `paper-rustle.wav` (paper rustle): impulse crackle with clumped rate bursts band-passed 1.8-8.5 kHz plus low crumple noise
- `fingers-tapping-wood.wav` (fingers tapping wood): eight soft wood knocks, three decaying modes plus a click, in two small rolls
- `cannon-fire.wav` (cannon fire): muffled low-passed noise boom, two falling sub-bass sines, long low rumble and hill echoes
- `bird-chirp.wav` (bird chirp): two short phrases of four harmonic whistle notes with glides, small room
- `rockfall.wav` (rockfall): rumble noise, early boulder thuds and about 150 decaying stone clacks, canyon room
- `distant-thunder.wav` (distant thunder): 30-140 Hz band noise under rolling swell envelope, mid rumble, wandering sub sine
- `pen-scratching.wav` (pen scratching): strokes of grainy 2.5-8.5 kHz noise with nib taps and pauses
- `carriage-wheels-and-hooves.wav` (carriage wheels and hooves): dirt-road rumble and grit with wheel wobble, iron-rim ticks, axle creaks, plus hoof thuds at a trot and faint harness bells
- `hurried-footsteps-on-bare-floor.wav` (hurried footsteps on bare floor): nine quick bare-foot slaps (band noise plus thud) in a stone room
- `horse-harness-jingle.wav` (horse harness jingle): trot-paced inharmonic bell sets with soft leather creaks
- `carriage-wheels.wav` (carriage wheels): the carriage wheel bed without hooves or bells: rumble, grit, rim ticks, creaks, no tonal engine content
- `soft-hand-claps.wav` (soft hand claps): four claps from clustered micro-impulses band-passed 0.8-3.8 kHz, room reverb
- `brass-chain-settling.wav` (brass chain settling): a decelerating cascade of small bright metal ticks with decaying amplitude
