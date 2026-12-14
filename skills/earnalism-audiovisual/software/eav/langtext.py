"""The text of a derived language and its child title root: never a translation step.

A derived language's text is `source.json` `translations[lang]` and nothing else; that block is part of the cleared
export the owner's G1 already covers. With none, the language is held (`makestate.LANG_STATUS` `held_no_text`): nothing
is written, nothing is invented and nothing is taken from the source language. This module reads documents and writes
the child root's `make/src.json`, `record.json` (through `init`) and `plan.json` only. It calls no model, network or
provider.

The child root is `<root>/langs/<lang>/`. Its scenes carry the source plan's scene ids and anchor ids, so the pictures
adopted from the source root line up scene for scene. A paragraph the source plan split across scenes is split here at
the same sentence index, and only when the translated paragraph has as many sentences; otherwise the language is
`unaligned` and the scene is never guessed."""
import json
from pathlib import Path

from . import languages, scenes
from .makestate import AI_LABEL
from .record import Record, sha256_file
from .text import estimate_seconds, sentences

CHILD_DIR = "langs"
SRC_FILE = "src.json"            # <child>/make/src.json: the Maison-export-shaped document `init` reads
ROOT_FROM_CHILD = "../.."         # the source root, relative to the child root
SCRIPT_SHARE = 0.5                # least share of a paragraph's letters that must be in the language's own script
CLEARANCE_KEYS = ("rights", "public_domain_evidence", "state", "clearance", "adapter")


class Unaligned(ValueError):
    """The translation cannot be laid onto the source plan. `.anchor` names the paragraph, `.why` says why."""

    def __init__(self, anchor, why):
        super().__init__(f"translation paragraph {anchor!r}: {why}" if anchor else why)
        self.anchor, self.why = anchor, why


class NoTranslation(ValueError):
    """The source has no `translations[lang]` text: the language is held, never invented."""


def child_root(root, lang) -> Path:
    return Path(root) / CHILD_DIR / lang


def _norm(text) -> str:
    return " ".join(str(text or "").split())


def translation(source, lang):
    """Exactly `source["translations"][lang]` when it is a dict with paragraph text, else None. No fallback, no other
    key: the source language's own units are never read here."""
    block = ((source or {}).get("translations") or {}).get(lang)
    if not isinstance(block, dict):
        return None
    for u in block.get("units") or []:
        for p in (u or {}).get("paragraphs") or []:
            if _norm((p or {}).get("text")):
                return block
    return None


def _in_script(text, lang) -> bool:
    sc = languages.script(lang)
    if sc is None:
        return True
    _, lo, hi = sc
    letters = [c for c in text if c.isalpha()]
    return not letters or sum(lo <= ord(c) <= hi for c in letters) / len(letters) >= SCRIPT_SHARE


def _by_anchor(tr) -> dict:
    out = {}
    for u in tr.get("units") or []:
        for p in (u or {}).get("paragraphs") or []:
            a = (p or {}).get("anchor_id")
            if a in out:
                raise Unaligned(a, "appears twice in the translation")
            out[a] = p
    return out


def scene_texts(plan, tr, lang) -> dict:
    """{scene_id: {"text", "blocks"}} from the translation's paragraphs, by anchor_id."""
    try:
        languages.get(lang)
    except ValueError as e:
        raise Unaligned(None, str(e)) from None
    if not isinstance(tr, dict):
        raise NoTranslation(f"no translations[{lang!r}] text: nothing to lay onto the plan")
    paras = _by_anchor(tr)
    uses = {}   # anchor -> [(scene_id, block)] in plan order
    for f in plan["plan"]["films"]:
        for sc in f["scenes"]:
            for b in sc["blocks"]:
                uses.setdefault(b["anchor_id"], []).append((sc["scene_id"], b))
    pieces = {}   # (scene_id, id(block)) -> translated block text
    for anchor, blocks in uses.items():
        p = paras.get(anchor)
        txt = _norm(p.get("text")) if p else ""
        if not txt:
            raise Unaligned(anchor, "has no text in the translation")
        if not _in_script(txt, lang):
            raise Unaligned(anchor, f"is not in the {languages.get(lang).get('script_name')} script of {lang!r}")
        if len(blocks) == 1:
            pieces[(blocks[0][0], id(blocks[0][1]))] = txt
            continue
        counts = [len(sentences(b["text"], lang)) for _, b in blocks]
        sents = sentences(txt, lang)
        if len(sents) != sum(counts):
            raise Unaligned(anchor, f"is split across {len(blocks)} scenes: the sentence count differs "
                                    f"(source {sum(counts)}, translation {len(sents)})")
        at = 0
        for (sid, b), n in zip(blocks, counts):
            pieces[(sid, id(b))] = " ".join(sents[at:at + n])
            at += n
    out = {}
    for f in plan["plan"]["films"]:
        for sc in f["scenes"]:
            blocks = [{"anchor_id": b["anchor_id"], "kind": b["kind"], "text": pieces[(sc["scene_id"], id(b))]}
                      for b in sc["blocks"]]
            out[sc["scene_id"]] = {"text": "\n\n".join(b["text"] for b in blocks), "blocks": blocks}
    return out


def _source(root) -> dict:
    return json.loads((Path(root) / "source.json").read_text(encoding="utf-8"))


def derived_src(root, lang) -> dict:
    """The child root's Maison-export-shaped document: the translation's units under the source's identity and
    clearance evidence, labelled AI translation, tied to the exact source by sha256."""
    src = _source(root)
    tr = translation(src, lang)
    if tr is None:
        raise NoTranslation(f"source.json has no translations[{lang!r}] text: the language is held, not translated")
    su, tu = src.get("units") or [], tr.get("units") or []
    if [u.get("unit_id") for u in su] != [(u or {}).get("unit_id") for u in tu]:
        raise Unaligned(None, "the translation's unit ids are not the source's, in order")
    sa = [p["anchor_id"] for u in su for p in u.get("paragraphs") or []]
    ta = [(p or {}).get("anchor_id") for u in tu for p in (u or {}).get("paragraphs") or []]
    if sa != ta:
        bad = next((a for a, b in zip(sa + [None], ta + [None]) if a != b), None)
        raise Unaligned(bad, "the translation's paragraphs are not the source's anchors, in order")
    doc = {"language": lang, "edition_id": src["edition_id"], "revision_id": src["revision_id"],
           "content_sha256": src["content_sha256"],
           **{k: src[k] for k in CLEARANCE_KEYS if k in src},
           "units": json.loads(json.dumps(tu)),
           "ai_translation": True, "label": AI_LABEL,
           "derived_from": {"root": ROOT_FROM_CHILD, "edition_id": src["edition_id"],
                            "source_sha256": sha256_file(Path(root) / "source.json"), "lang": lang}}
    for k in ("title", "author", "closing"):
        if k in tr:
            doc[k] = tr[k]
    return doc


def derived_plan(plan, tr, lang) -> dict:
    """The source plan with the same films, units and scene ids, each scene's text and blocks from the translation.
    `seconds` and `keyframes` are re-estimated (informational)."""
    texts = scene_texts(plan, tr, lang)
    wpm = plan.get("wpm", 120)
    films = []
    for f in plan["plan"]["films"]:
        out = []
        for sc in f["scenes"]:
            t = texts[sc["scene_id"]]
            secs = estimate_seconds(t["text"], lang, wpm)
            out.append({**sc, "text": t["text"], "blocks": t["blocks"], "seconds": secs,
                        "keyframes": scenes._keyframes(secs)})
        films.append({**f, "scenes": out})
    return {**plan, "plan": {**plan["plan"], "films": films}, "language": lang}


def derived_problems(src, src_path) -> list:
    """Why a derived export is not the one `lang-root` writes from its source root (empty: it is). Used by
    `cli._validate_export`, so an adapter source's clearance still binds the cleared input while the text is checked
    against the parent's own translation instead of a re-run of the adapter."""
    d = src.get("derived_from")
    if not isinstance(d, dict):
        return ["derived_from is not an object"]
    out = []
    if src.get("ai_translation") is not True or src.get("label") != AI_LABEL:
        out.append(f"a derived language is labelled {AI_LABEL!r} (ai_translation true)")
    parent = (Path(src_path).resolve().parent.parent / str(d.get("root"))).resolve() / "source.json"
    if not parent.is_file():
        return out + [f"derived_from.root {d.get('root')!r} holds no source.json"]
    if sha256_file(parent) != d.get("source_sha256"):
        return out + ["derived_from.source_sha256 is not the source root's source.json as it is now"]
    try:
        psrc = json.loads(parent.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return out + [f"the source root's source.json cannot be read ({e})"]
    lang = d.get("lang")
    if lang != src.get("language") or len({d.get("edition_id"), src.get("edition_id"), psrc.get("edition_id")}) != 1:
        out.append("derived_from does not name this language and edition")
    tr = translation(psrc, lang)
    if tr is None or tr.get("units") != src.get("units"):
        out.append("the units are not the source root's translations[lang] text")
    return out


# ---------------------------------------------------------------------------------------------- the child root
def build_child(root, lang, out=print) -> int:
    """Write `<root>/langs/<lang>/make/src.json`, run `init` there and write `plan.json` from `derived_plan`, with
    the `init`/`plan` events and `lang/derived {lang, source_sha256, plan_sha256}`. Never overwrites: a child that
    exists for another source sha is refused, the same source is a no-op."""
    import argparse

    from . import cli   # lazily: cli imports this module's checks
    root = Path(root)
    src_sha = sha256_file(root / "source.json")
    child = child_root(root, lang)
    if (child / "record.json").is_file():
        for e in Record.load(child).data["events"]:
            d = e.get("detail") or {}
            if (e["stage"], e["result"]) == ("lang", "derived") and d.get("lang") == lang:
                if d.get("source_sha256") == src_sha:
                    out(f"{lang}: the child root {child} is already derived from this source ({src_sha}); nothing changed.")
                    return 0
                raise cli.Stop(f"the child root {child} was derived from source {d.get('source_sha256')}, and the "
                               f"source is now {src_sha}; lang-root never overwrites a child",
                               "Keep the child as it is; the owner decides how a changed source reaches this language")
        raise cli.Stop(f"the child root {child} exists but has no lang/derived event (an unfinished lang-root)",
                       "Root inspects the child root by hand; lang-root never overwrites or removes it")
    rec = Record.load(root)
    plan = cli._plan(rec)
    tr = translation(_source(root), lang)
    if tr is None:
        raise cli.Stop(f"source.json has no translations[{lang!r}] text: {lang} is held (held_no_text), not translated",
                       "Only the cleared export's translations may supply it; nothing here translates")
    try:
        dplan = derived_plan(plan, tr, lang)
        doc = derived_src(root, lang)
    except Unaligned as e:
        raise cli.Stop(f"{lang} is unaligned: {e}", "The cleared translation must follow the source's paragraphs "
                       "and sentence counts; fix it in the export, never here") from None
    dplan["voice"] = cli._story_preset(lang)
    src_path = child / "make" / SRC_FILE
    if src_path.exists():
        raise cli.Stop(f"{src_path} exists without a child record", "lang-root never overwrites; root inspects it")
    cli._write_json(src_path, doc)
    cli.cmd_init(argparse.Namespace(source=str(src_path), slug=rec.data["title_slug"], root=str(child),
                                    ledger=None, title_caps=None, pipeline=rec.data.get("pipeline") or "legacy"))
    crec = Record.load(child)
    crec.data["source"].update({k: doc[k] for k in ("ai_translation", "label", "derived_from")})
    crec._save()
    path = cli._write_json(child / "plan.json", dplan)
    crec.add_artifact("plan", path, {"films": len(dplan["plan"]["films"]), "series": dplan["plan"]["series"]})
    flags = [sc["scene_id"] + ":" + sc["flag"] for f in dplan["plan"]["films"] for sc in f["scenes"] if sc["flag"]]
    crec.event("plan", "ok", {"films": len(dplan["plan"]["films"]), "flags": flags,
                              "voice": dplan["voice"]["preset_key"]})
    crec.event("lang", "derived", {"lang": lang, "source_sha256": src_sha, "plan_sha256": sha256_file(path)})
    out(f"{lang}: child root {child} ({AI_LABEL}), {sum(len(f['scenes']) for f in dplan['plan']['films'])} scene(s) "
        "with the source plan's ids.")
    return 0
