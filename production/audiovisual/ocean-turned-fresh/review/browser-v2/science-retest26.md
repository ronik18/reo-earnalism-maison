# Ocean v2.6 · Independent science retest

**Six passes and one hold.** I found no remaining unsupported factual assertion in the registered narration or captions. The previous OC-141 objection is resolved for ordinary runoff. **R-A2 remains open** because the master visibly includes model dates absent from the register, with a source-range discrepancy in shot 48. I cannot certify every displayed number. This finding supersedes the earlier science hold for the items retested here.

| Contract | Disposition | Independent finding |
|---|---|---|
| R-A1 | PASS | 128 included OC entries reconstruct the frozen script. Splitting 020, 031, 076 and 132 produces 132 unique rows. All 86 factual rows map to opened evidence groups B–J, with 52 S, 28 P and 6 D. The other 23 premises and 23 cues are identifiable. |
| R-A2 | HOLD | Spoken and authored quantitative examples check out. Native dates in shots 38 and 48 are missing from sources.md. See frame evidence below. |
| R-A3 | PASS for script | The register explicitly incorporates the [independent readings](science26.md) and retained supplement. Together these support the central S claims, named principles and D inputs. The NOAA salinity reference qualifies for the constant exception. The NASA current illustration supplies no quantitative narration forecast or class M prediction. |
| R-A4 | PASS | The opening specifies one removal, water retained and initial conditions fixed. Today identifies present footage, Model identifies hypothetical overlays. The return to saline feedwater and the final brine comparison are now clear. |
| R-A5 | PASS | Fish risk, sheltered bays, ventilation and possible circulation changes stay conditional. The runoff comparison is restricted to ordinary supply. No death clock, quantitative climate outcome or recovery date is implied. |
| R-A6 | PASS | Checked all six exclusions against the reconstructed narration and both caption texts. The film questions or rejects complete current shutdown and salt destruction by freezing. It asserts none of the listed predictions, including unchanged Pacific colour. |
| R-A7 | PASS for narration | Independent review found no class X narration remaining. This finding does not resolve the separate displayed-date issue. |

## Reproduction and scope

I reran register26.py in memory, replacing its final write with an equality assertion against sources.md. The generated register matched exactly. The script hash check and all arithmetic assertions passed. The SRT matches the script after the generator’s whitespace, case and apostrophe normalization. I extracted the master’s embedded subtitle stream through a pipe and its whitespace-normalized wording matched the SRT. The 80 conform entries are contiguous and account for all 12,762 frames at 24 fps (531.75 s). I inspected decoded master samples, including native-resolution date crops. This is a source and picture retest using the frozen script and embedded text for narration, without a separate word-by-word audio audition.

## Missing displayed numbers

The upper right of the encoded picture carries dates within asset sv3827. They are absent from both the conform overlay list and the full register. R-A2 explicitly covers numbers shown, including source dates as the register already does for the night lights and ISS still.

| Shot | Master time → visible label | Interpretation |
|---|---|---|
| 38 | 04:55 → Jul 2005, 04:57 → Aug 2005, 05:01 → Sep 2005 | Historical surface-current model time, consistent with NASA’s published range. |
| 48 | 05:58 → Mar 2005, 06:00 → Apr 2005, 06:04.400 → May 2005 | Historical illustration labelled “No forecast”. All three dates precede the range stated on the linked page. |

[NASA SVS 3827, Perpetual Ocean](https://science.nasa.gov/svs/perpetual-ocean/) describes “June 2005 through December 2007”. These samples establish what the film displays. They do not establish that the specific dated export shares the summary’s start date. Register the six month/year labels as source model time and reconcile the earlier sequence against the exact dated NASA variant. Do not treat the apparent mismatch as proof of false physics or silently shift the dates. No other unregistered quantitative claim was identified in the material checked.

## Retest evidence

- **Hull and salt, OC-002–021 and 144.** At 00:03 the opening is a question, 00:14 marks the model stripe, and 00:26 accompanies the explicit thought experiment. At 00:41, 01:09 and 01:15 the values agree with B. [NOAA](https://oceanservice.noaa.gov/facts/whysalty.html) gives the approximate mass fraction. 1,000 g × 35/1,000 = 35 g. By [Archimedes’ principle](https://openstax.org/books/college-physics-2e/pages/11-7-archimedes-principle), constant area and mass give 10 m × (1,025 kg/m³)/(1,000 kg/m³) = 10.25 m, up 25 cm or 2.5%. The inset is 400/80 = 5× linearly, confirmed in finish26.py and labelled on screen. The closing stripe is marked Model at 07:53.
- **Fish, OC-026–051 and 146.** I opened [Maine’s anatomy text](https://zam.umaine.edu/wp-content/uploads/sites/96/2013/09/BonyFishAnatomy.pdf#page=6) and confirmed “Gill cover behind the eye”. This closes the locator issue alongside [WA fisheries](https://marinewaters.fish.wa.gov.au/resource/fish-anatomy/?pdf_export=1#page=11) and [Hawaiʻi](https://manoa.hawaii.edu/exploringourfluidearth/biological/fish/structure-and-function-fish). At 01:49 and 02:28 the cyan arrows reverse toward the more concentrated side. At 02:12 the cell model exports salt toward seawater. The earlier renal, teleost and salmon readings support the physiological distinction.
- **Winter and circulation, OC-052–106, 132–135 and 147–148.** At 03:18 both bays start at 6 °C. At 03:41 the 6/4/2 °C comparison labels equal mass and exaggerated volume. At 03:52, 04:01, 04:15 and 04:24 the layers, liquid seawater at 0 °C, freezing near −2 °C and pockets are distinguished. [NOAA](https://oceanservice.noaa.gov/facts/oceanfreeze.html) supports 0 − (−1.9) = 1.9 °C. At 04:33 and 05:32 the no-brine claim is explicitly a freshwater model. At 05:41 the cold surface is likewise modelled. [NSIDC](https://nsidc.org/learn/parts-cryosphere/sea-ice/science-sea-ice) supports redistribution. At 07:11 and 08:02 the comparison returns to present sea ice. The surface visualization at 06:00 explicitly disclaims prediction.
- **Chemistry, OC-113–128.** I opened [Harvard’s hydration discussion](https://projects.iq.harvard.edu/files/lifesciences1abookv1/files/3_-_thermodynamics_acidity_revised_9-24-2018.pdf#page=6) and confirmed “only a small fraction” becomes carbonic acid. [NPS](https://www.nps.gov/subjects/caves/growing-speleothems.htm) supplies soil and rock context. Shots 58–59 span 06:52.833–07:06.458, enclosing OC-126–128 at 06:54.945–07:06.395. Decoded samples at 06:56, 07:03 and 07:05.8 read “Today / Salty ocean”. This resolves the feedwater issue for [WHOI’s magnesium and sulphate chemistry](https://www.whoi.edu/oceanus/feature/the-cauldron-beneath-the-seafloor/).
- **Balance and rainfall, OC-137–143.** At 07:26 the net-input label concerns salt mass. Concentration also depends on water mass. Shot 66 spans 07:41.542–07:45.000, enclosing OC-141 at 07:41.750–07:44.990. At 07:43 the frame says “Scenario / Ordinary runoff”. [WHOI](https://www.whoi.edu/press-room/news-release/whoi-study-calculates-volume-and-depth-of-the-worlds-oceans/) reports “1.332 billion cubic kilometers”. [NOAA](https://oceanservice.noaa.gov/facts/riversnotsalty.html) estimates “four billion tons of dissolved salts” annually. Representative stock = 1.332 × 10⁹ km³ × 10⁹ m³/km³ × 1,000 kg/m³ × 0.035 = 4.662 × 10¹⁹ kg. Assigning an entire ordinary year to one morning at a deliberately generous 1,100 kg/ton gives 4.4 × 10¹² kg. Ratio = 9.43801 × 10⁻⁸, below 10⁻⁷. This supports “only a little” and the single-drop conclusion without assuming same-morning arrival or predicting future runoff.
- **Other displayed dates.** At 04:50 the [NASA night lights](https://science.nasa.gov/svs/earth-at-night-2/) identify 2012. At 07:37 and 08:30 the sunset and credit agree with [NASA’s Expedition 71 gallery](https://www.nasa.gov/gallery/expedition-71-image-gallery/page/6/) for iss071e067117 on 8 May 2024. The direct JSC record was unavailable in the web reader. CC BY 4.0 is recorded as a licence version. No rights review was undertaken.

## SHA-256 scope

- final26/ocean-master-v2.6.mp4 — 717b82710bdf23c4f14e10a8d926b52c613a4375e3da1f407cf47fdfbc9db663
- sources.md — 196383bd3c01dbc96e892e97fd08034e51c8a4ee17eebd87ce69aa51a684bfa3
- register26.py — 78e7e50a4ef63913020d5632d3cf76eec2d10d8bb8d44deaac641f6e69711c1c
- final26/Ocean.en.srt — ed4bbea501fcc021902f3da97fdfdf1f7f43dcb0947a9b94ec9f9743528d3e58
- conform-26.json — ab13343eae4c1bd79c88c55fab6e75b8715871b6f9ba571da365e855c6240190
