# Ocean v2.6 · Independent R-A2 addendum

**PASS.** The two new rows in [sources.md](sources.md#native-nasa-date-labels--a2) account for all six model month/year labels observed in the master, with their scenarios. The earlier [R-A2 hold](science-retest26.md) is closed. No other requirement was reassessed.

## Source verification

I read the local selector and metadata without running the downloader. In development/library/polar, agency.py assigns sv.json entry 3827[0] to sv3827.mp4. It matches the registered [NASA export](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a003800/a003827/perpetual_ocean_1080p30.mp4). The original is 449,237,340 bytes, 1920 × 1080 at 30000/1001 fps. Its SHA-256 matches the register and conform. The text of register26.md is included intact in sources.md.

I decoded the upper-right counter directly from the original. The first pass continues from Sep 2007 at 87.5 s through Oct, Nov and Dec. These are consecutive frames in presentation order, numbered from zero.

| Original frame | Presentation time (s) | Visible date |
|---:|---:|---|
| 2737 | 91.324567 | Dec 2007 |
| 2738 | 91.357933 | Jan 2005 |

The reset occurs **inside the NASA export**, before shot 48’s 96 s source start. At 92.500 s frame 2772 still reads Jan 2005. Frame 2773 switches to Feb at 92.525767 s, explaining why a seek to the next frame can give a different reading. The register’s other samples also agree, including Apr at 97.5 s, May at 102.5 s and Jun at 107.5 s, all 2005. The [catalogue range](https://science.nasa.gov/svs/perpetual-ocean/) therefore does not describe every printed counter value. This check establishes the export’s own labels, without dating observations or independently validating the simulation.

## Master comparison

| Row | Master interval, end exclusive | Verified visible model time |
|---|---|---|
| A2-38 | 04:54.750–05:03.250 | Jul, Aug, Sep 2005 · surface flow illustration |
| A2-48 | 05:58.000–06:04.542 rounded | Mar, Apr, May 2005 · illustration only, no forecast |

The conform gives 204 and 157 frames at 24 fps. I checked the source excerpts against the previous master samples and decoded the final 12 master frames of both shots again. They end in Sep and May respectively.

**Precision note.** The register’s “Exact source interval” is offset plus shot duration. For shot 38, source frame 485 at 16.183 s already reads Oct 2005, just inside the nominal 7.700–16.200 s window. The last master sample corresponds nominally to 7.700 + 203/24 = 16.1583 s and still shows Sep. October is absent from the displayed shot. “Nominal source window” would be more precise. This does not leave a displayed number uncovered.

## Checked SHA-256 values

- sv3827.mp4 — 81e910599cba485d3231bfc8624338529ce625b91343918fc1f638fea36fed37
- final26/ocean-master-v2.6.mp4 — 717b82710bdf23c4f14e10a8d926b52c613a4375e3da1f407cf47fdfbc9db663
- register26.md — 847af8d0dddf785ccc1ad5aada0e6a110f4ca14e54494e57680f479f9f3d570f
- sources.md — 865c74dd5b227134577dea83cfb15c7785221e1ba51411a6c92bc0d8b196be26
