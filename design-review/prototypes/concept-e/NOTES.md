# Concept E · The Reading Room (home, library, reader, listener, video)

Status: design mock for owner review. Pages: index, library (working filters), reader (comfort panel), listen (simulated playback), watch (simulated video).
Rebuild: `python3 build.py`. Content is illustrative: Listen/Watch availability for titles 0, 4, 10 is mock data, playback is simulated, chapters and scenes are placeholders, Bengali strings are titles/author names only.

Design: DESIGN.md baseline (Ivory, Dark Burgundy, Metallic Gold; Cormorant, DM Sans, Source Serif 4, Noto Bengali) plus
- signature element: procedurally generated marbled endpaper (SVG displacement; no image weight) on hero panel, closing band and the Listen/Watch rooms
- gilt frames, corner ornaments and a gold foil shelf ledge
- three mode bookmarks (Read, Listen, Watch) in deep emerald, sapphire and plum: PROPOSED deviation from DESIGN.md, needs owner approval
- one story, three modes: header modes switch plus a resume position across reader, listener and video

Known gaps: reader at 320 px needs re-audit after the modes wrap fix; no screen-reader or real-device test; Bengali reading text not yet included in the reader; logo box on dark pages is a placeholder treatment.
