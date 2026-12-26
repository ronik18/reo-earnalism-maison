# Titles and thumbnail brief, first draft (v1)

DRAFT v1, not reviewed, not approved. Written on 18 December 2026, before any master exists. No image is made, nothing
is uploaded or tested on a platform. Sentence numbers (S1 to S77) count the tagged sentences of
`docs/media-studio/flagship/earth-stops/script-v7.5.md` in order, the numbering its reviews use (S43 and S64 are the
reviewed ones). The timing file counts sentences differently from about S26 on (see `README.md`).

Contract rows that govern this file (`prove/contract-v3.json`, frozen 18 December 2026): R-F2 (the title does not
promise a prediction the film does not make; the thumbnail shows only content that is in the film and may not imply
an instant event as fact for the gradual case; principal review passes), R-E5 (no agency as speaker), R-E7 (no NASA
insignia, logotype or wording of endorsement anywhere in the film or its description; the shot 24 photograph is never
presented as the stopped Earth), R-B2 and X-FS-2 (no map of a final arrangement of land and sea for a stopped Earth),
X-C7 and gate c7 (release is the owner's), rejection criterion X-EF-H6 (no implied NASA endorsement).

## 1. Titles

The checker reads the lines that start with `Working title:` and `Alternative title n:`. A title is at most 100
characters (the upload code's limit) and has no angle bracket.

Working title: What Would Happen If Earth Stopped Rotating?

Alternative title 1: If Earth Stopped Rotating: Three Cases, No Forecast

Alternative title 2: What If Earth Lost Its Spin? Three Cases, With Limits

Alternative title 3: A Day That Lasts a Year: What If Earth Had No Spin Left?

Alternative title 4: Earth Is Slowing, Gently: What If It Stopped?

| title | sentence that supports it | risk of over-claiming | note |
|---|---|---|---|
| Working title | S67 "So, what would happen if Earth stopped rotating?" and the film's own title (contract `title`) | Low to medium. "Would happen" promises an answer; the film gives three conditional cases and says "None of this is a forecast." (S71). A viewer may expect one prediction. The title is a question, which keeps the thought experiment a thought experiment. | The contract's title; R-F2 asks the principal to review it against the finished film. |
| Alternative 1 | S5 "Three cases: the solid ground stopping dead, a slow fade, and a planet with no spin left anywhere."; S71 "None of this is a forecast." | Low. It says what the film does not do. It may read as defensive and pull fewer clicks; that is a reach question, not a truth question, and no figure about reach is claimed anywhere in this package. | 51 characters. |
| Alternative 2 | S5 for "three cases"; S24 "Suppose the whole planet, core, sea and air included, has no spin left."; limits stated in S15, S33, S52 ("No model we could open...", "Nothing we could open tells us...", "the pages we read give no answer"). | Low to medium. "Lost its spin" is looser than "stopped rotating" and may suggest a real event; "With Limits" is the film's own stance. | The script says "spin" and "no spin left"; it never says "lost". Wording of the title is the owner's. |
| Alternative 3 | S70 "If nothing at all were left spinning, the Sun would rise in the west almost everywhere, a day would last a year, ..." and S24. | Medium to high. It puts one case's result in the headline. The condition survives only in the question "What If ... Had No Spin Left?", and "almost everywhere" (S29, S70) is left out. It must not become a statement ("A Day Would Last a Year") and must not be used without the question. | Weakest on R-F2; kept as the example of what to be careful with. |
| Alternative 4 | S72 "The real Earth is doing something much gentler."; S74 "although Earth's spin is slowing on average ..."; S77 "Left alone, that braking would end only when a day matched a lengthened month, not at a standstill." | Low to medium. "Gently" echoes "much gentler" (S72) but the film says nothing about how fast or how safe the slowing is beyond the figures it gives. The title does not say Earth will never stop; S77 is conditional ("Left alone") and the title must not harden it. | Puts the real, slow change first and the thought experiment second. |

Phrases to keep out of every title and description, because no sentence supports them and they promise what the film
does not: "NASA confirms", "scientists prove", "will happen", "guaranteed", "the truth about", "doomsday", "end of the
world", "what really happens". `check_package.py` refuses these in the description and in the title lines above.

## 2. Thumbnail brief (1280 x 720, 16:9, no image made)

Source view. Build it from one frame of the finished master that shows plate PL-1, the full-disc daylight view of
today's Earth (the first frame of the moving clip MV-3, rendered again at 3840 x 2160; used in shot 31 and, as moving
clip MV-3, in shots 59 and 64, the real Earth today). Reasons: it is a computer render from NASA maps that the film
contains; it shows Earth turning today and so is not a picture of a stopped Earth; and the independent review of the
4K plates (decisions row `plates_4k_reviewed`, 18 December 2026, 08:22 UTC) found no high finding on it and set one
limit, a crop window of at least 2,560 px where cloud fills it, which a full-frame use does not touch. That review is
of the plate, not of any finished shot. The thumbnail frame must be cut from the master after the master is
accepted, never from the plate file.
Second choice, if the owner wants the thought experiment itself: the stopped globe of shots 3, 4 and 53 (plate PL-2,
caption on shot 03 "Earth held still", contract v5); the caption must then stay in the frame, because the picture is a
globe held still for the question and not an event.

Text, at most four words, in Inter (the film's own font, rights rows `font-inter-*`, SIL OFL 1.1):
- first choice: "IF EARTH STOPPED?" (three words);
- others: "NO SPIN LEFT?" (S5, S24) or "THREE CASES" (S5).
A question mark stays. No number is needed; "1,674 km/h" is in the film (S1) and may be used instead of words, alone.

Legibility at 390 px wide (the contract's phone test is 390 px for captions; the values below are this draft's
proposal, not a record's): view the reduced image at 390 x 219 px, not the 1280 x 720 file. The text's cap height is at
least 12 per cent of the image height (26 px at 390 px wide), the text sits on a darkened band or on open sky or sea
with a contrast of at least 4.5 to 1 measured on the reduced image, and each word can be read by someone who has not
seen the full-size file. Keep the text out of the outer 5 per cent of the frame (a safe margin, this draft's proposal).

Must NOT appear:
- the NASA logo, insignia or logotype, any agency name or seal, or wording that suggests an agency made, checked or
  backed the film (R-E7, X-EF-H6). The film's own NASA credit is in the description and on the end card only.
- the photograph of shot 24, or any real photograph. The rights note on that photograph covers editorial use in the
  film; it says promotional uses such as thumbnails and cover art are not covered
  (`rights/nasa-iss071e067117-evidence.md` section 8, item 2). Using it here would also put a picture of today's
  Earth beside a title about a stopped one.
- a destroyed city, flooded coast, fire, explosion, crowd, vehicle or any disaster picture: the film shows none of
  them, and the script says nothing about damage to buildings or people.
- a map of where land and sea would end up on a stopped Earth (R-B2, X-FS-2), a tide arrow, or a drawn "after" view.
- any real person, face or silhouette of one; any crew member of the photograph, by picture or by name.
- anything the film does not show: no extra planet, no Moon crashing in, no cracked or split globe, no stars that
  are not in the master, no counter or clock that the film does not have.
- wording that turns the question into an event: no "BREAKING", no "STOPS NOW", no date, no arrow of sudden stop; the
  film's gradual case (case two) is not a sudden stop, and R-F2 forbids implying an instant event as fact for it.
- a figure the film does not give, a claim of success or reach, or any promise to the viewer.

Process. The principal reviews the finished thumbnail against R-F2 and this list, with the master's frame it was cut
from named by frame number. The owner chooses: `AGENTS.md` (owner amendment of 5 December 2026) keeps the owner's own picks and every publication with the owner. A platform's own title and thumbnail test is the owner's to use.
