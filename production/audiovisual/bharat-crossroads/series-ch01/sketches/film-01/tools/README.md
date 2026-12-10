Resume kit for the 10 sketch shots still to draw (Nehru x9, Ayub Khan x1) when Wikimedia stops answering 429.
Run from a scratch dir holding these files: `python3 dl.py` (patient downloader, honours Retry-After, writes ph/<slug>.jpg + .json, needs the first two: n_b2 and ayub),
`python3 build.py` (draws each clip in table.json to its shot + 1 s and writes sketches/film-01/<scene>/sketch.json),
look at each clip, then `python3 finalize.py` (sources.json + decisions rows) and `python3 -m eav.cli import-sketch --root <series-ch01> --spec sketches/film-01/<scene>/sketch.json`.
Nehru shots default to one CC0 photo (n_b2, crop verified on 7 Dec) with different seeds; better: add the NARA 1949 and White House 1961 photos named in dl.py and set their crops after viewing.
