# Blind reviews of Version 1 (16 Dec 2026)

Film: `film-01-live-1080p-full.mp4`, sha256 `8df59ffcf3938860779edfe84318a3464957388fff0588d5410fc930c00cdbbb`
(private R2, `deliverables/thakurda/2026-12-14j`).

Three AI reviewers worked without the repository, the production records or the makers' own assessment. They saw
pictures only: contact sheets at one frame per 4 s, full frames at one per 8 s, the first 120 s at 1 fps, and twelve
4 s motion samples. **Nobody listened to the film, and no reviewer watched it play from start to end.** AI review
is not human validation; the owner's review is a separate gate.

- `viewer.json`, `viewer.md`: story, hook and viewer experience over the whole film.
- `visual-a.json`, `visual-a.md`: picture defects, 0:00 to 14:16.
- `visual-b.json`, `visual-b.md`: picture defects, 14:16 to the end.
- `consolidated.json`: the 317 reviewer rows merged to 134 rows, one per scene and defect kind, with every time,
  the worst severity, and root's first assignment of a root-cause class (to be confirmed per class, not per row).

Time stamps printed on the full frames run about 4 s early; `consolidated.json` corrects for that.
Root checked these frames against the master and confirms them: melted hands and a radiator at 8:08, a bare electric
bulb at 12:48, a headless man at 18:40 to 18:42, the girl drawn as a small child at 26:08. The viewer reviewer's
suspicion of changed caption words at 5:30, 22:18 and 27:24 is not confirmed: the letter-by-letter comparison with
the cleared edition (`../../evidence/v1-objective-20261216.json`, M-01) finds only the two approved deviations.
