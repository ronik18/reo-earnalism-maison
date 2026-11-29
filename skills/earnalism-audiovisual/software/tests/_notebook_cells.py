"""Find a job notebook's pipeline cells by what they contain, never by their position.

A notebook carries guard cells (the re-run guard, the GPU and L4-fallback check, model access, an sfx
or gate cell) between the cells a resume test drives, and their number differs by kind and job, so a
test that unpacks the cell list by index breaks whenever a guard is added.
"""

MARKERS = {
    "config": "DRIVE_JOB_DIR =",
    "clock": "def may_start",
    "verify": 'INPUT_ZIP = OUT_DIR / "inputs.zip"',
    "manifest": "earnalism.audiovisual-outputs.v1",
}


def index_of(cells, part):
    """The index of the one cell holding MARKERS[part]; fails loudly on none or several."""
    hits = [i for i, c in enumerate(cells) if MARKERS[part] in c]
    if len(hits) != 1:
        raise AssertionError("expected one %s cell (%r), found %d" % (part, MARKERS[part], len(hits)))
    return hits[0]


def pipeline(cells):
    """(run, config, clock, verify, generate, manifest): the cells a fake Colab session runs.

    run is the first cell (`RUN = False`); generate is the cell right after verify (the model cell).
    Guard cells and any post-generation gate cell are left out: they need a GPU, Drive or the network.
    """
    if cells[0].strip() != "RUN = False":
        raise AssertionError("the first code cell is not RUN = False")
    config, clock, verify, man = (index_of(cells, p) for p in ("config", "clock", "verify", "manifest"))
    if not config < clock < verify < man - 1:
        raise AssertionError("pipeline cells out of order: %r" % ((config, clock, verify, man),))
    return cells[0], cells[config], cells[clock], cells[verify], cells[verify + 1], cells[man]
