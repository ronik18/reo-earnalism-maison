# Tool licences of the Earth-stops film's picture and sound makers (audit, 17 Dec 2026)

Not legal advice and not a clearance. This audit reads licence words as installed on the machine that made the renders. It
answers one question for the two rows `render-earth-views` and `render-vector-diagrams` in `rights/assets.json`: does any
licence of a tool that touches the output frames or audio say something about the output? Quotes are at most 20 words.
Paths marked SITE are under `/tmp/claude-0/s/225564268549/scratchpad/render/venv/lib/python3.13/site-packages/` (the render
environment named by the lane READMEs and by `render.sh`). Nothing was installed, fetched or run to make a picture or sound;
files were only read.

## 1. Finding in one paragraph

No licence text we could open places a condition on the pictures or sound that these tools produce, except where the text is
the GPL, whose own wording is quoted below (it covers output only if the output is itself a covered work). Two things stop
the render rows from moving to PASS today: (a) Blender's own licence text and the licensor's FAQ were not available (the
installed wheel carries only the word "GPL-3.0" in its metadata, and the Blender site was refused by the proxy), and (b)
Blender ships its own colour-management files (AgX LUTs and OCIO config) that shape every final Earth frame, and their licence
file (`ocio-license.txt`, named in the config header) is not in the installed wheel. The diagram row has a smaller gap: the
tools read are clear, but the final clips are not accepted and the encoder and tool chain are shared with the Earth row. Both rows
therefore stay HOLD, with a stated reason each (section 4).

## 2. Tools that touch the output (installed version, licence, evidence)

Role: E = Earth views lane (`docs/media-studio/render/`), V = vector diagram lane (`render/vector/`), S = sound
(`production/audiovisual/earth-stops/sound/`, `skills/earnalism-audiovisual/software/eav/mix.py`), F = film assembly
(`eav/film.py`).

| # | Tool | Version | Role | Licence as the installed package states it | Evidence path | Condition on output found in the licence | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | Python interpreter | 3.13.18 | E, V, S | Python Software Foundation licence (file `LICENSE.txt`: "Copyright (c) 2001-2024 Python Software Foundation") | `/usr/local/lib/python3.13/LICENSE.txt` | none found; a language runtime, not an image maker | PASS |
| 2 | bpy (Blender as a Python module; draws the surface pass with Cycles, grades with AgX) | 5.3.1 (Blender 5.3.1) | E | Metadata field only: "License: GPL-3.0". No licence text file ships in the wheel (no LICENSE or COPYING under `bpy/` or in the dist-info) | SITE `bpy-5.3.1.dist-info/METADATA`; GPL text read from `/usr/share/common-licenses/GPL-3` (sha256 begins 3972dc97) | see section 3; GPL-3 section 2 speaks of output; Blender's own FAQ not opened | HOLD: Blender's own licence text and the licensor's statement on output were not available; one lawyer or owner read needed |
| 3 | Blender colour-management files used by `grade_png()` (config.ocio, AgX LUTs `AgX_Base_sRGB.cube` and others, ICC profiles) | shipped with bpy 5.3.1 | E | config header: "Based on original AgX by Troy Sobotka" and "See ocio-license.txt for details."; ICC README: "CC0-1.0 license" | SITE `bpy/5.3/datafiles/colormanagement/config.ocio`, `.../colormanagement/icc/README.md` | none found, but the licence file the header points to (`ocio-license.txt`) is not in the wheel, so the AgX terms were not read | HOLD: licence file named but absent |
| 4 | OpenImageDenoise (inside bpy; the Earth lane uses "16 samples + denoise" for shot A) | library `libOpenImageDenoise` 2.5.0 (file name) | E | not stated in the wheel; no licence file | SITE `bpy/lib/libOpenImageDenoise_core.so.2.5.0` (file name only) | not read | HOLD with row 2 (bundled library; the wheel lists no licence file for it) |
| 5 | numpy | 2.5.5 | E, V, S | "License-Expression: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0" | SITE `numpy-2.5.5.dist-info/licenses/LICENSE.txt` | none; BSD terms are about redistributing the software | PASS |
| 6 | Pillow | 13.0.0 | E, V (frame saving, textures, grain) | "licensed under the open source MIT-CMU License" | SITE `pillow-13.0.0.dist-info/licenses/LICENSE` | none | PASS |
| 7 | OpenEXR (Python binding, writes and reads the linear surface pass) | 3.5.5 | E | BSD-style text: "Redistribution and use in source and binary forms, with or without modification, are permitted" | SITE `openexr-3.5.5.dist-info/licenses/LICENSE.md` | none | PASS |
| 8 | Manim Community | 0.22.1 | V | "License-Expression: MIT"; files `LICENSE` (3Blue1Brown LLC, 2018) and `LICENSE.community` (Manim Community Developers, 2024) | SITE `manim-0.22.1.dist-info/licenses/LICENSE` and `LICENSE.community` | none; MIT asks that the notice stay with copies of the software | PASS |
| 9 | ManimPango (text layout) | 0.7.1 | V | "License: MIT", copyright Naveen M K | SITE `manimpango-0.7.1.dist-info/licenses/LICENSE` | none | PASS |
| 10 | pycairo (vector drawing used by Manim) | 1.29.2 | V | "License: LGPL-2.1-only OR MPL-1.1" (metadata only, no licence file in the dist-info) | SITE `pycairo-1.29.2.dist-info/METADATA` | none read; the LGPL text was not opened because the wheel carries none | PASS for the programme (library under a lesser licence, metadata only); open question 3 |
| 11 | Other Manim dependencies imported when Manim runs (moderngl 5.13.0 MIT, glcontext 3.2.0 MIT, moderngl-window 3.1.1 MIT, pyglet 2.1.19, svgelements 1.9.6 MIT, skia-pathops 0.9.2 BSD-3-Clause, mapbox-earcut 2.1.0 ISC, isosurfaces 0.1.2 MIT, networkx 3.7 BSD-3-Clause, pyglm 2.8.5 "Zlib AND MIT", scipy 1.18.1 BSD, av 19.1.0 BSD-3-Clause, pydub 0.25.1 MIT) | as listed | V (Manim's own imports; the lane code does not import them itself) | as listed in each METADATA | SITE `<name>-<version>.dist-info/METADATA` | none found; all are permissive in metadata. Their licence files were not each opened | PASS (metadata only) |
| 12 | Manim bundled non-code files | 0.22.1 | V | shader files only (`renderer/shaders/*.glsl`); no bundled picture, texture or font found by listing the package's non-Python files (first 20 listed) | SITE `manim/renderer/shaders/` | no picture or sound asset shipped | PASS |
| 13 | ffmpeg (encodes lane frames to mp4 and does all audio conversion and loudness work) | 7:6.1.1-3ubuntu5 (Debian/Ubuntu package) | E, V, S, F | Debian copyright file: "licensed under the GNU General Public License version 2 or later"; the package is built with `--enable-gpl` and "the resulting binaries are licensed under GPL v2+" | `/usr/share/doc/ffmpeg/copyright` (sha256 begins 2be0250f) and `ffmpeg -version` configuration line (contains `--enable-gpl`, `--enable-libx264`, `--enable-libx265`, `--enable-libmp3lame`) | see section 3; the GPL text does not itself say the output is a covered work | HOLD pending the one general GPL-output read in section 3 |
| 14 | x264 (libx264-164, version 2:0.164.3108+git31e19f9-1; H.264 encoder used for every mp4 the lanes and film assembly write) | 0.164.3108 | E, V, F | Debian copyright: "License: GPL-2+" and "also available under a commercial proprietary license" | `/usr/share/doc/libx264-164/copyright` (sha256 begins b8b4d68a) | see section 3 | HOLD with row 13 |
| 15 | ffmpeg native AAC encoder and the loudnorm / alimiter filters (film audio, 192 kbit/s) | part of ffmpeg 6.1.1 | S, F | covered by the ffmpeg package licence above | same as row 13 | no condition on output found in the licence words; patent licences for AAC and H.264 are a separate subject this audit did not read | HOLD with row 13; patent question noted in open question 4 |
| 16 | LAME (libmp3lame0 3.100-6build1; MP3 for the audiobook edition only, not the film mix) | 3.100 | F (audiobook route only) | Debian package; LGPL as the package states | `dpkg -l` row only; licence file not opened | not on the film's picture or sound path | not rated (outside this film) |
| 17 | Sound synthesis code `sound/sfx/make_sfx.py`, `sound/wavio.py`, `sound/arrange_mix.py` | repository code, numpy and the standard `wave` module | S | Earnalism's own code; the three interface sounds are original synthesis with a CC0-1.0 declaration by the author | `production/audiovisual/earth-stops/sound/sfx/licences.json` | none; no input recording | PASS for the tool; the CC0 declaration itself is a rights statement the owner confirms (see `sfx/make_sfx.py` header). Sound rows are not part of this task |
| 18 | OpenCV headless (quality gates in the skill: `eav/qc.py`, `touchup.py` and others) | 5.1.0.95 in `/tmp/claude-0/s/225564268549/scratchpad/venv` | QC only | "Apache-2.0" per `requirements-touchup.txt` line | `skills/earnalism-audiovisual/software/requirements-touchup.txt` | the Earth lanes do not import it; the skill uses it to measure and to touch up generated clips | not on the Earth path as read; not rated |

Test-only tools (pytest 9.1.1 and plugins) were excluded as the task asked. The faster-whisper, sherpa-onnx and parakeet
recognisers in the scratch venv and the narration voice model only check or make narration; they are not part of the picture or
mix chain and have their own rows or tasks.

## 3. What the GPL texts say about output (literal)

- GPL-3 (the licence word on the Blender wheel), `/usr/share/common-licenses/GPL-3`, section 2: "The output from running a covered
  work is covered by this License only if the output, given its content, constitutes a covered work." Read literally: the output of
  a GPL program is under the GPL only when the output itself is a covered work, which for a rendered picture or an encoded video
  is a question about the content. Our frames are made from NASA maps, our own drawing code and procedural noise, with no Blender
  code or Blender data file copied into the picture. We found no sentence in the GPL text that places a condition on such output.
  This is a reading of the text, not a legal conclusion.
- GPL-2 (ffmpeg and x264, "GPL v2+"), `/usr/share/common-licenses/GPL-2`, section 0: "the output from the Program is covered only if its contents
  constitute a work based on the Program". Same reading: the text places no condition on output unless the output is itself a work
  based on the program, and "whether that is true depends on what the Program does". An encoder such as x264 does not copy its own
  code into the video it writes, but whether any part of an encoder's or filter's data can be said to sit in the output is a lawyer's
  question; we found no such sentence.
- Blender's own FAQ on rendered output: we tried once to open `https://www.blender.org/about/license/`; the agent proxy answered
  403 (the host is not allowed). Could not open; no workaround tried. The wording the project itself uses about output is therefore
  not on file.
- x264 states a commercial licence is also available; no x264 text read says the encoder licence reaches the encoded video.

The GPL-3 and GPL-2 texts we read place no condition on output that we could find beyond the "covered work" sentences above;
Blender's own statement on output was not available, so the question stays open and is listed below.

## 4. Bundled assets that can end up in the output

| Asset | Where | Used by our code? | Licence stated | Row proposal |
|---|---|---|---|---|
| AgX view transform: `AgX_Base_sRGB.cube` and the config `config.ocio`, in `bpy/5.3/datafiles/colormanagement/` | bpy wheel | Yes: `grade_png()` sets `view_transform = 'AgX'` for every Earth view, and shot A sets `Standard` or a named transform in `earth_scene.py` | header names Troy Sobotka and the AgX project; points to a missing `ocio-license.txt` | New row `blender-agx-colour-files` (kind: tool data that shapes the grade; licence: not read; HOLD until the licence file is read). Not a picture or sound |
| ICC profiles `srgb_rec709_display.icc` etc. | same folder `icc/` | possibly embedded when images are written by Blender | README: "CC0-1.0 license" | covered by the same row, licence stated |
| HDRI and matcap images in `bpy/5.3/datafiles/studiolights/` | bpy wheel | No: the world in `earth_scene.py` is black plus procedural Voronoi stars; no studio light, HDRI or matcap is loaded | `world/license.txt`: "All HDRIs are licensed as CC0." (Poly Haven) | no row needed because they are not used; record "unused" |
| Blender's bundled fonts (Inter, DejaVu Sans Mono, Noto): in `bpy/5.3/datafiles/fonts/` | bpy wheel | not in the render path read (no Blender text object found by search); the repository fonts rows cover the film's type | not read | none |
| Blender asset library `datafiles/assets/` (brushes, nodes) | bpy wheel | No | `assets/LICENSE` is CC0 1.0 Universal | none |
| Noise and Voronoi textures | procedural nodes inside Blender code, not image files | Yes: clouds detail noise, stars | generated at render time by the tool; no file | none beyond the render row |
| Manim: no picture, font or sound shipped; only shaders | manim package | n/a | MIT | none |
| Inter type used by the diagrams | Debian `fonts-inter` 4.0+ds-1 | Yes | "License: OFL-1.1 and Apache-2.0" | already covered by the six font rows; older Shot A used DejaVu Sans (not read) |
| Sound effects from a tool library | none found: the three interface sounds are made by `make_sfx.py` | n/a | CC0-1.0 declared by the author | rows belong to the sound task |

## 5. Verdict on the two rows

| Row | Verdict | Reason |
|---|---|---|
| `render-earth-views` | HOLD | Blender/bpy 5.3.1: the licence text is not in the installed package and the licensor's page could not be opened; the AgX colour files that grade every frame point to a licence file the wheel does not contain; the GPL-3 text read says output is covered only if it is itself a covered work. Also, the renders are not final: four benchmark views are unaccepted, so no final frame hashes exist |
| `render-vector-diagrams` | HOLD | Manim 0.22.1 and its direct dependencies read as permissive and PASS; the row stays HOLD because the final clips are not accepted, the clips are encoded by the same GPL ffmpeg and x264 as the Earth row, and the older Shot A that used DejaVu Sans was not read |

Verdict counts of the 18 table rows: PASS 10 (rows 1, 5, 6, 7, 8, 9, 10, 11, 12, 17; row 10 and row 17 carry a stated limit),
HOLD 6 (rows 2, 3, 4, 13, 14, 15), not rated 2 (rows 16 and 18).

## 6. Open questions (for the owner or a lawyer)

1. Does a rendered picture made by Blender (GPL-3.0) carry any condition from the programme's licence? Blender's own wording on
   output was not available; the GPL-3 sentence read is quoted in section 3.
2. Do the AgX look-up files that Blender ships (licence file `ocio-license.txt`, absent from the wheel) place any condition on
   frames graded with them? Read the file from Blender's source or release archive.
3. pycairo is "LGPL-2.1-only OR MPL-1.1" by metadata only. Confirm no condition reaches pictures drawn with it.
4. Patent licensing for the H.264 and AAC encodings is a different subject from the software licences above; it was not read here.
5. Whether the "work based on the Program" test of GPL-2 can ever be met by encoder output (ffmpeg, x264) is a lawyer's question; the text is quoted in section 3.
6. If the final render is made on another machine (Colab or a rented GPU), the tool versions there are not covered by this audit.

## 7. What was not checked

- Blender's website licence and FAQ pages (proxy refused `www.blender.org`, one try, no workaround).
- Licence texts of the libraries inside the bpy wheel (OpenImageDenoise, OpenColorIO, OpenImageIO, embree, MaterialX, OpenVDB and so on);
  the wheel carries none and they were not fetched.
- The upstream project pages of every package (only installed metadata and shipped licence files were read).
- The other 15 shell libraries of the Pillow and numpy wheels (`pillow.libs`, `numpy.libs`: libpng, libjpeg, libwebp, openblas and others).
- Whether the film's own acceptance will use any machine other than this container; no final frame or final audio hash exists to
  tie this audit to.
- Narration voice model, music, sound rows, NASA and font rows, regions outside the US, any legal conclusion.

## 8. Addendum, 17 December 2026: evidence filed by the second reader (not read here)

Another reader, working on the owner's machine, filed
`production/audiovisual/earth-stops-second-host/tool-licence-evidence-20261217.json` on the branch
`codex/earth-support-20261217`. This container could not open the same pages (the proxy refuses them), so what follows is that
reader's report, not our own reading, and it moves no row.

- Blender's own licence guide (`release/license/license.md`) of the exact build behind bpy 5.3.1
  (commit `6dba84d904e6d8ed72ba6c96396bd0417bf821b5`): 186,175 bytes, sha256
  `8e95c341a29695beb0a08d078ec8e5b8a2d91ea006eef18a6d52e04153920c93`. The reader read the GPL-3 section 2 sentence on output there
  (the same sentence quoted in section 3 above). This closes the gap "Blender's own licence text was not available" as a filed
  text by hash; it is still not a legal reading of whether our frames are a covered work.
- The colour config of that build (`config.ocio`, sha256 begins `066a440e`) is byte-identical to the one in the Mac wheel. The
  file its header points to, `ocio-license.txt`, is absent from the wheel and from the tracked source tree of that build. The AgX
  look-up data's terms therefore remain unread. The BSD licence of the OpenColorIO code is a different thing from the terms of
  the authored look-up files and is not treated as covering them.
- Blender's website page on licensing was refused to that reader too (HTTP 403); only an indexed excerpt was seen, with no file
  hash. It is not counted as evidence.

State after this addendum: row 2 (bpy) keeps HOLD for a lawyer's or the owner's read of the output question, now with the
licensor's text filed by hash; row 3 (AgX colour files) keeps HOLD because the licence file is still missing; `render-earth-views`
stays HOLD. Question 2 of section 6 stands.
