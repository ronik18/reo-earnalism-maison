"""Per-language constants read from references/languages.json (schema eav.languages/1).

Story profile, caption characters per second, the passage-length estimate and the script block of each language live
in data, never in code. A language that is not in the file is refused with an error naming the file (`get`);
`caption_cps` alone falls back to the file's default, as the caption check always did for a language it had no cap for."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "references" / "languages.json"
SCHEMA = "eav.languages/1"
_cache: dict = {}


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def _validate(doc, path) -> dict:
    def bad(why):
        raise ValueError(f"{path} is not a valid {SCHEMA} language file: {why}")
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        bad(f"schema must be {SCHEMA!r}")
    langs = doc.get("languages")
    if not isinstance(langs, dict) or not langs:
        bad("'languages' must be a non-empty object")
    if not _num(doc.get("default_caption_cps")):
        bad("'default_caption_cps' must be a positive number")
    for code, row in langs.items():
        if not isinstance(row, dict):
            bad(f"{code}: must be an object")
        if not isinstance(row.get("story_profile"), str) or not row["story_profile"]:
            bad(f"{code}: 'story_profile' must be a non-empty string")
        for k in ("caption_cps", "passage_cps_estimate"):
            if not _num(row.get(k)):
                bad(f"{code}: {k!r} must be a positive number")
        r = row.get("script_range")
        if r is not None and not (isinstance(r, list) and len(r) == 2 and all(isinstance(c, str) and len(c) == 1 for c in r)
                                  and ord(r[0]) <= ord(r[1])):
            bad(f"{code}: 'script_range' must be null or [first character, last character]")
        if r is not None and not (isinstance(row.get("script_name"), str) and row["script_name"]):
            bad(f"{code}: a language with a script_range needs a 'script_name'")
    return doc


def _doc() -> dict:
    p = Path(PATH)
    try:
        st = p.stat()
        key = (str(p), st.st_mtime_ns, st.st_size)
        if key not in _cache:
            _cache.clear()
            _cache[key] = _validate(json.loads(p.read_text(encoding="utf-8")), p)
        return _cache[key]
    except OSError as e:
        raise ValueError(f"cannot read the language file {p} ({e})") from e
    except json.JSONDecodeError as e:
        raise ValueError(f"{p} is not valid JSON ({e})") from e


def codes() -> tuple:
    """The language codes, in the file's order."""
    return tuple(_doc()["languages"])


def get(lang: str) -> dict:
    langs = _doc()["languages"]
    if lang not in langs:
        raise ValueError(f"language {lang!r} is not in {PATH} (known: {', '.join(langs)}); add its row there, "
                         "never in code")
    return langs[lang]


def story_profile(lang: str) -> str:
    return get(lang)["story_profile"]


def caption_cps(lang: str) -> float:
    row = _doc()["languages"].get(lang)
    return float(row["caption_cps"] if row else _doc()["default_caption_cps"])


def passage_cps(lang: str) -> float:
    return float(get(lang)["passage_cps_estimate"])


def script(lang: str):
    """(name, first code point, last code point) of the language's own script block, or None."""
    row = get(lang)
    r = row["script_range"]
    return None if r is None else (row["script_name"], ord(r[0]), ord(r[1]))


def scripts() -> dict:
    """{code: (name, lo, hi)} for every language that has its own script block."""
    return {c: script(c) for c in codes() if get(c)["script_range"] is not None}
