"""The release decision of one master: PASS, HOLD or FAIL (references/release-compliance.md).

`decide(title_root, film_path)` recomputes eleven mandatory gates from the title's own records and writes
`release/decision-<12 hex>.json` (schema eav.release-decision/1). It takes no status from its caller. `verify_decision`
is the pure check other code calls before it does anything with a film: it recomputes the same gates from the records as
they are now and accepts only a current PASS for the exact master bytes. A decision written by hand therefore proves
nothing: only the records can produce a PASS.

Fail closed: a missing file, an unknown value, an "unverified" and an open item are HOLD; a record that shows a
violation is FAIL. A PASS is not a publication, not a legal opinion and not a worldwide guarantee: it covers the active
regions of contracts/publication-policy.json only, and publishing still needs the owner's release decision.
No network, no provider call, no secret; `decide` writes one file under the title root.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "eav.release-decision/1"
CLEARANCE_SCHEMA = "eav.script-clearance/1"
ASSETS_SCHEMA = "eav.asset-rights/1"
DISCLOSURE_SCHEMA = "eav.disclosure/1"
NARRATION_SCHEMA = "eav.narration-verification/1"
RULES = 2                       # raise when a gate's rule changes: an older decision is then stale (2: origin and ownership claim)
POLICY = "contracts/publication-policy.json"
REPO = "@repo/"
GATES = ("prove.verdict", "script.facts", "script.originality", "script.ownership", "assets.rights", "voice.licence",
         "music.licence", "sound.licence", "narration.verification", "regions.eligibility", "disclosure.attribution")
STATUSES = ("PASS", "HOLD", "FAIL")
CLEARANCE_DECISIONS = ("editorial_approval", "factual_verification", "originality", "ownership", "legal_release")
ASSET_KINDS = ("visual", "data", "font", "model", "voice", "music", "sound")
ASSET_FIELDS = ("id", "kind", "used_in", "source_url", "licence", "licence_evidence", "commercial_use", "regions",
                "attribution", "ai_generated")
HEARERS = ("listener", "audio_model")
# What a music or sound row is and what ownership it claims (references/release-compliance.md, "Origin and ownership").
ORIGINS = ("human_authored", "ai_generated", "ai_assisted", "script_synthesised", "third_party_licensed", "public_domain")
OWNERSHIP_CLAIMS = ("none_asserted", "owner_authorised_use", "licensed_use", "dedicated_cc0", "exclusive_owned")
MODEL_MADE = ("ai_generated", "ai_assisted")          # origins that need the full model-output evidence below
SOUND_KINDS = ("music", "sound")
CONTENT_ID_RESULTS = ("no_match", "match", "inconclusive")
PLATFORMS = ("youtube", "instagram")
GENERATION_KEYS = ("model", "revision", "weight_sha256", "seed", "prompt", "steps", "output_sha256")
_SHA = re.compile(r"^[0-9a-f]{64}$")


class Refused(ValueError):
    """`decide` cannot run at all (no film file, no policy file)."""


def _sha_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def decision_sha256(doc: dict) -> str:
    body = {k: v for k, v in doc.items() if k != "decision_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def find_repo_root(start):
    for folder in [Path(start).resolve(), *Path(start).resolve().parents]:
        if (folder / POLICY).is_file():
            return folder
    return None


class _Reader:
    """Reads files under the title root (or `@repo/` paths under the repository) and remembers each one's sha256."""

    def __init__(self, root: Path, repo):
        self.root, self.repo, self.seen = root, repo, {}

    def path(self, rel: str):
        if not isinstance(rel, str) or not rel:
            return None
        base, name = (self.repo, rel[len(REPO):]) if rel.startswith(REPO) else (self.root, rel)
        if base is None:
            return None
        p = (base / name).resolve()
        try:
            p.relative_to(base)
        except ValueError:
            return None
        return p if p.is_file() else None

    def note(self, rel: str) -> bool:
        p = self.path(rel)
        if p is None:
            return False
        self.seen[rel] = _sha_file(p)
        return True

    def json(self, rel: str, schema: str):
        """(document, None) or (None, reason)."""
        if not self.note(rel):
            return None, f"{rel} does not exist"
        try:
            doc = json.loads(self.path(rel).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None, f"{rel} is not readable JSON"
        if not isinstance(doc, dict) or doc.get("schema") != schema:
            return None, f"{rel} is not a {schema} record"
        return doc, None


def _gate(gid, status, evidence, open_items):
    return {"id": gid, "status": status, "evidence": sorted(set(evidence)), "open": list(open_items)}


def _worst(statuses) -> str:
    return "FAIL" if "FAIL" in statuses else "HOLD" if "HOLD" in statuses else "PASS"


def _decision(reader, block, name, src):
    """One of the five clearance decisions -> (status, open items). PASS needs who, when, evidence on disk, nothing open."""
    if not isinstance(block, dict) or block.get("status") not in STATUSES:
        return "HOLD", [f"{name}: no decision recorded in {src}"]
    listed = block.get("open")
    opens = [f"{name}: {x}" for x in listed] if isinstance(listed, list) else [f"{name}: its open list is missing"]
    if block["status"] == "FAIL":
        return "FAIL", opens or [f"{name}: recorded as FAIL"]
    status = block["status"]
    if not block.get("by") or not block.get("at"):
        status, opens = "HOLD", opens + [f"{name}: who decided and when is not recorded"]
    evidence = block.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        status, opens = "HOLD", opens + [f"{name}: no evidence file is named"]
    else:
        for rel in evidence:
            if not reader.note(rel):
                status, opens = "HOLD", opens + [f"{name}: evidence {rel} does not exist"]
    if status == "PASS" and opens:
        status = "HOLD"                       # a PASS with open items is not a PASS
    return status, opens


def _asset_problems(reader, row):
    """(status, open items) of one asset row."""
    ident = row.get("id") if isinstance(row, dict) else None
    if not isinstance(row, dict) or not ident or row.get("kind") not in ASSET_KINDS:
        return "HOLD", ["an asset row has no id or no known kind"]
    opens, status = [], "PASS"
    missing = [k for k in ASSET_FIELDS if k not in row]
    if missing:
        status, opens = "HOLD", [f"{ident}: missing {', '.join(missing)}"]
    use = row.get("commercial_use")
    if use == "no":
        return "FAIL", opens + [f"{ident}: its licence does not allow commercial use"]
    if use != "yes":
        status, opens = "HOLD", opens + [f"{ident}: commercial use is {use if use else 'not recorded'}"]
    if not row.get("licence"):
        status, opens = "HOLD", opens + [f"{ident}: no licence recorded"]
    ev = row.get("licence_evidence")
    if not isinstance(ev, dict) or not _SHA.match(str(ev.get("sha256"))) or not reader.note(str(ev.get("path") or "")):
        status, opens = "HOLD", opens + [f"{ident}: the licence page as read is not on file with its hash"]
    elif reader.seen[ev["path"]] != ev["sha256"]:
        status, opens = "HOLD", opens + [f"{ident}: the licence evidence file changed since it was recorded"]
    if not _SHA.match(str(row.get("sha256"))):
        # made material: the generation receipt itself must be on file and still be the bytes that were recorded
        rec = row.get("generation_record")
        if not isinstance(rec, dict) or not _SHA.match(str(rec.get("sha256"))) or not reader.note(str(rec.get("path") or "")):
            status, opens = "HOLD", opens + [f"{ident}: neither a sha256 nor a generation record on file with its hash"]
        elif reader.seen[rec["path"]] != rec["sha256"]:
            status, opens = "HOLD", opens + [f"{ident}: its generation record changed since it was recorded"]
    if not isinstance(row.get("ai_generated"), bool):
        status, opens = "HOLD", opens + [f"{ident}: ai_generated is not stated"]
    o_status, o_opens = _origin_problems(reader, row, ident)
    return _worst([status, o_status]), opens + o_opens


def _bound_file(reader, ident, what, entry):
    """Open items when `entry` ({path, sha256}) is not a file on record with that hash, still unchanged."""
    if not isinstance(entry, dict) or not _SHA.match(str(entry.get("sha256"))) or not reader.note(str(entry.get("path") or "")):
        return [f"{ident}: {what} is not on file with its hash"]
    if reader.seen[entry["path"]] != entry["sha256"]:
        return [f"{ident}: {what} changed since it was recorded"]
    return []


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _generation_problems(reader, ident, rec):
    """The generation record of a model-made sound: model id and revision, weight hashes, seed, prompt, steps and the
    output's sha256, read from the file the row names."""
    p = reader.path(str(rec.get("path") or "")) if isinstance(rec, dict) else None
    try:
        doc = json.loads(p.read_text(encoding="utf-8")) if p else None
    except (OSError, ValueError):
        doc = None
    if not isinstance(doc, dict):
        return [f"{ident}: the generation record is not a readable JSON object"]
    if "model" not in doc and "repo" in doc:
        doc = {**doc, "model": doc["repo"]}
    bad = [k for k in GENERATION_KEYS if doc.get(k) in (None, "", [], {})]
    if isinstance(doc.get("weight_sha256"), dict) and not all(_SHA.match(str(v)) for v in doc["weight_sha256"].values()):
        bad.append("weight_sha256")
    if not _SHA.match(str(doc.get("output_sha256"))) and "output_sha256" not in bad:
        bad.append("output_sha256")
    return [f"{ident}: the generation record lacks {', '.join(sorted(set(bad)))}"] if bad else []


def _origin_problems(reader, row, ident):
    """(status, open items) of a row's origin and ownership claim. FAIL: a record that says model output is human-made or
    exclusively owned. HOLD: anything required and missing. Never PASS on a licence label alone."""
    kind, ai = row.get("kind"), row.get("ai_generated")
    origin, claim = row.get("origin"), row.get("ownership_claim")
    required = kind in SOUND_KINDS or ai is True
    if not required and origin is None and claim is None:
        return "PASS", []
    status, opens = "PASS", []

    def hold(msg):
        nonlocal status
        status = _worst([status, "HOLD"])
        opens.append(f"{ident}: {msg}")

    def fail(msg):
        nonlocal status
        status = "FAIL"
        opens.append(f"{ident}: {msg}")

    for name, value, allowed in (("origin", origin, ORIGINS), ("ownership_claim", claim, OWNERSHIP_CLAIMS)):
        if value is None:
            if required:
                hold(f"{name} is not stated")
        elif value not in allowed:
            hold(f"{name} {value!r} is not one of {', '.join(allowed)}")
    if ai is True and origin == "human_authored":
        fail("model output is recorded as human-authored")
    if ai is True and claim == "exclusive_owned":
        fail("model output is recorded as exclusively owned")
    if origin in MODEL_MADE and ai is False:
        fail(f"origin is {origin} but ai_generated is false")
    if ai is True and origin == "script_synthesised":
        fail("a model's output is recorded as made by deterministic code")
    if ai is True and origin == "public_domain":
        hold("model output is not accepted as public domain without evidence of its own")
    words = row.get("owner_words")
    if claim == "dedicated_cc0" and origin in ("script_synthesised", "human_authored") + MODEL_MADE \
            and not (isinstance(words, dict) and _text(words.get("quote")) and _text(words.get("at"))):
        hold("a CC0 dedication by Earnalism itself is the owner's decision: it needs the owner's own words (owner_words: "
             "quote and at); a third party's dedication, with its evidence, is not affected")
    if claim == "exclusive_owned":
        missing = _bound_file(reader, ident, "the ownership evidence", row.get("ownership_evidence"))
        if missing:
            status, opens = _worst([status, "HOLD"]), opens + missing
    if kind not in SOUND_KINDS or status == "FAIL" or origin not in MODEL_MADE + ("script_synthesised",):
        return status, opens
    if origin == "script_synthesised":
        more = _bound_file(reader, ident, "the generating script", row.get("generating_script"))
        if claim not in ("dedicated_cc0", "owner_authorised_use"):
            more.append(f"{ident}: a script-made sound needs ownership_claim dedicated_cc0 or owner_authorised_use")
        words = row.get("owner_words")
        if not isinstance(words, dict) or not _text(words.get("quote")) or not _text(words.get("at")) \
                or not reader.note(str(words.get("record") or "")):
            more.append(f"{ident}: the owner's words (quote, date, record on file) are not cited")
        return _worst([status, "HOLD" if more else "PASS"]), opens + more
    more = []         # a model-made sound; the licence as read and the licence itself are checked for every row above
    rec = row.get("generation_record")
    more += _bound_file(reader, ident, "the generation record", rec)
    if not more:
        more += _generation_problems(reader, ident, rec)
    if row.get("commercial_use") == "yes" and not _text(row.get("commercial_use_clause")):
        more.append(f"{ident}: the licence clause that allows commercial use is not quoted (commercial_use_clause)")
    cid = row.get("content_id")
    if not isinstance(cid, dict) or cid.get("checked") is not True or not _text(cid.get("method")) \
            or not _text(cid.get("at")) or cid.get("result") not in CONTENT_ID_RESULTS:
        more.append(f"{ident}: no Content ID check is recorded (checked, method, result, at)")
    elif cid["result"] == "match":
        status = "FAIL"
        opens.append(f"{ident}: the Content ID check recorded a match")
    elif cid["result"] == "inconclusive":
        more.append(f"{ident}: the Content ID check was inconclusive")
    mon = row.get("monetisation")
    if not isinstance(mon, dict) or not all(_text(mon.get(p)) for p in PLATFORMS):
        more.append(f"{ident}: no monetisation note for each of {', '.join(PLATFORMS)}")
    if row.get("attribution") is None and not _text(row.get("attribution_reason")):
        more.append(f"{ident}: attribution is null without a reason (attribution_reason)")
    if not _text(row.get("restrictions")):
        more.append(f"{ident}: redistribution and synchronisation limits are not recorded (restrictions)")
    return _worst([status, "HOLD" if more else "PASS"]), opens + more


def _prove_gate(reader, root, film_sha):
    from . import prove
    evidence = []
    folder = root / "prove"
    for p in sorted(folder.glob("contract-v*.json")) + [folder / n for n in (
            "versions.json", "tests.jsonl", "gates.jsonl", "scores.jsonl", "defects.jsonl")]:
        rel = p.relative_to(root).as_posix()
        if reader.note(rel):
            evidence.append(rel)
    try:
        entries = [e for e in prove.versions(root) if e.get("film_sha256") == film_sha]
        if not entries:
            return _gate("prove.verdict", "HOLD", evidence, ["this exact master is not a registered film version"])
        v = prove.verdict(root, entries[-1]["version"])
    except (prove.Refused, OSError, ValueError, KeyError, TypeError) as e:
        return _gate("prove.verdict", "HOLD", evidence, [f"no acceptance verdict can be computed ({type(e).__name__})"])
    word = v.get("verdict")
    if word == "ACCEPTED":
        return _gate("prove.verdict", "PASS", evidence, [])
    reasons = [str(r) for r in (v.get("reasons") or [])][:12] or [f"the contract's verdict is {word}"]
    return _gate("prove.verdict", "FAIL" if word == "REJECTED" else "HOLD", evidence, reasons)


def _compute(title_root, film_path, repo_root=None) -> dict:
    """Everything of the decision document except decided_at and decision_sha256."""
    root = Path(title_root).resolve()
    film = Path(film_path).resolve()
    repo = Path(repo_root).resolve() if repo_root else find_repo_root(root)
    if not film.is_file():
        raise Refused(f"there is no film file at {film_path}")
    try:
        film_rel = film.relative_to(root).as_posix()
    except ValueError:
        raise Refused("the film must be inside its title root") from None
    reader = _Reader(root, repo)
    try:
        policy = json.loads(reader.path(REPO + POLICY).read_text(encoding="utf-8"))
        active = [str(r) for r in policy["whitelist"]]
        assert active and len(set(active)) == len(active)
    except (AttributeError, OSError, ValueError, KeyError, TypeError, AssertionError):
        raise Refused(f"{POLICY} with a whitelist of active regions is required") from None
    reader.note(REPO + POLICY)
    film_sha = _sha_file(film)
    gates = [_prove_gate(reader, root, film_sha)]

    # the script: five separate decisions; the owner's approval of the wording is editorial_approval only
    src = "rights/script-clearance.json"
    clearance, why = reader.json(src, CLEARANCE_SCHEMA)
    decisions = {}
    script_sha = None
    script_open = []
    if clearance is None:
        script_open = [why]
    else:
        script = clearance.get("script") if isinstance(clearance.get("script"), dict) else {}
        script_sha = script.get("sha256")
        if not reader.note(str(script.get("path") or "")) or reader.seen[script["path"]] != script_sha:
            script_open = ["the script file is not the one the clearance record names by hash"]
            script_sha = None
        for name in CLEARANCE_DECISIONS:
            decisions[name] = _decision(reader, clearance.get(name), name, src)
    for gid, name in (("script.facts", "factual_verification"), ("script.originality", "originality"),
                      ("script.ownership", "ownership")):
        status, opens = decisions.get(name, ("HOLD", []))
        if script_open and status != "FAIL":
            status = "HOLD"
        gates.append(_gate(gid, status, [src], script_open + opens))

    # assets, by kind
    asrc = "rights/assets.json"
    assets, why = reader.json(asrc, ASSETS_SCHEMA)
    rows = assets.get("assets") if assets and isinstance(assets.get("assets"), list) else []
    none_used = assets.get("none_used") if assets and isinstance(assets.get("none_used"), dict) else {}
    judged = [(row, *_asset_problems(reader, row)) for row in rows]

    def kind_gate(gid, kinds, may_be_absent):
        if assets is None:
            return _gate(gid, "HOLD", [asrc], [why])
        mine = [(s, o) for row, s, o in judged if isinstance(row, dict) and row.get("kind") in kinds]
        opens = [x for _, o in mine for x in o]
        if not mine:
            stated = may_be_absent and all(isinstance(none_used.get(k), str) and none_used[k].strip() for k in kinds)
            return _gate(gid, "PASS" if stated else "HOLD", [asrc],
                         [] if stated else [f"no {' or '.join(kinds)} row, and the record does not state that none is used"])
        return _gate(gid, _worst([s for s, _ in mine]), [asrc], opens)

    broken = [(s, o) for row, s, o in judged if not isinstance(row, dict) or row.get("kind") not in ASSET_KINDS]
    g = kind_gate("assets.rights", ("visual", "data", "font", "model"), False)
    if broken:
        g = _gate("assets.rights", _worst([g["status"]] + [s for s, _ in broken]), [asrc],
                  g["open"] + [x for _, o in broken for x in o])
    gates.append(g)
    gates.append(kind_gate("voice.licence", ("voice",), False))
    gates.append(kind_gate("music.licence", ("music",), True))
    gates.append(kind_gate("sound.licence", ("sound",), True))

    # narration: two recognisers on the selected takes AND a recorded hearing
    nsrc = "voice/narration-verification.json"
    narr, why = reader.json(nsrc, NARRATION_SCHEMA)
    if narr is None:
        gates.append(_gate("narration.verification", "HOLD", [nsrc], [why]))
    else:
        opens, status = [], "PASS"
        both = narr.get("differences_heard_by_both")
        hearing = narr.get("hearing") if isinstance(narr.get("hearing"), dict) else {}
        takes = narr.get("takes")
        if type(both) is not int or both < 0:        # a bool, a float, a string and a negative are not a count
            status, opens = "HOLD", opens + ["the count of differences heard by both recognisers is not a recorded whole number"]
        elif both > 0:
            status, opens = "FAIL", opens + [f"{both} difference(s) from the script heard by both recognisers"]
        if not isinstance(narr.get("recognisers"), list) or len(set(map(str, narr.get("recognisers") or []))) < 2:
            status, opens = _worst([status, "HOLD"]), opens + ["fewer than two independent recognisers"]
        if not isinstance(takes, list) or not takes or not all(
                isinstance(t, dict) and _SHA.match(str(t.get("sha256"))) for t in takes):
            status, opens = _worst([status, "HOLD"]), opens + ["the selected takes are not listed by sha256"]
        if script_sha is None or (narr.get("script") or {}).get("sha256") != script_sha:
            status, opens = _worst([status, "HOLD"]), opens + ["verified against a script other than the cleared one"]
        if hearing.get("status") == "FAIL":
            status, opens = "FAIL", opens + ["the recorded hearing failed the narration"]
        elif (hearing.get("status") != "PASS" or hearing.get("kind") not in HEARERS or not hearing.get("by")
              or not hearing.get("at")):
            status, opens = _worst([status, "HOLD"]), opens + [
                "no recorded hearing by a listener or an authorised audio model"]
        gates.append(_gate("narration.verification", status, [nsrc], opens))

    # disclosure and credits, checked against the assets record
    dsrc = "rights/disclosure.json"
    disc, why = reader.json(dsrc, DISCLOSURE_SCHEMA)
    disclosure, attribution = None, []
    if disc is None:
        gates.append(_gate("disclosure.attribution", "HOLD", [dsrc], [why]))
    else:
        opens, status = [], "PASS"
        good = [row for row in rows if isinstance(row, dict)]
        credits = disc.get("description_credits") if isinstance(disc.get("description_credits"), list) else []
        if not isinstance(disc.get("synthetic_voice"), bool) or not disc.get("synthetic_or_altered_picture") \
                or not disc.get("platform_label"):
            status, opens = "HOLD", opens + ["synthetic voice, synthetic or altered picture, or the platform label is not stated"]
        if disc.get("synthetic_voice") is False and any(r.get("kind") == "voice" and r.get("ai_generated") is True
                                                        for r in good):
            status, opens = "FAIL", opens + ["the voice is recorded as AI-generated and the disclosure says it is not"]
        made = [r for r in good if r.get("kind") in SOUND_KINDS and (r.get("ai_generated") is True
                                                                       or r.get("origin") in MODEL_MADE)]
        if made and disc.get("synthetic_music_or_sound") is False:
            status, opens = "FAIL", opens + ["music or sound is recorded as model-made and the disclosure says it is not"]
        elif made and disc.get("synthetic_music_or_sound") is not True:
            status, opens = _worst([status, "HOLD"]), opens + ["model-made music or sound is not disclosed "
                                                              "(synthetic_music_or_sound)"]
        for row in good:
            line = row.get("attribution")
            if line and line not in credits:
                status, opens = _worst([status, "HOLD"]), opens + [f"{row.get('id')}: its credit line is not in the description credits"]
        if assets is None:
            status, opens = _worst([status, "HOLD"]), opens + ["no assets record to check the credits against"]
        disclosure = {k: disc.get(k) for k in ("synthetic_voice", "synthetic_or_altered_picture", "platform_label")}
        if "synthetic_music_or_sound" in disc:
            disclosure["synthetic_music_or_sound"] = disc["synthetic_music_or_sound"]
        attribution = [str(c) for c in credits]
        gates.append(_gate("disclosure.attribution", status, [dsrc, asrc], opens))

    # regions: the policy's active list, each needs the script's legal and editorial decisions and every asset there
    legal, legal_open = decisions.get("legal_release", ("HOLD", ["legal_release: no decision recorded"]))
    editorial, editorial_open = decisions.get("editorial_approval", ("HOLD", ["editorial_approval: no decision recorded"]))
    per_region = (clearance or {}).get("legal_release", {}).get("regions") if clearance else None
    regions, ropen = {}, list(script_open) + legal_open + editorial_open
    for code in active:
        state = "ELIGIBLE"
        if legal == "FAIL":
            state = "BLOCKED"
        elif legal != "PASS" or editorial != "PASS" or script_open or assets is None or not rows:
            state = "HELD"
        if isinstance(per_region, dict) and per_region.get(code) != "PASS" and state == "ELIGIBLE":
            state = "BLOCKED" if per_region.get(code) == "FAIL" else "HELD"
            ropen.append(f"{code}: the script's legal release is {per_region.get(code) or 'not recorded'} there")
        for row, s, _ in judged:
            where = row.get("regions") if isinstance(row, dict) else None
            covered = where == "all-active" or (isinstance(where, list) and code in where)
            if s == "FAIL" and state != "BLOCKED":
                state = "BLOCKED"
            elif (s != "PASS" or not covered) and state == "ELIGIBLE":
                state = "HELD"
                if not covered:
                    ropen.append(f"{code}: {row.get('id') if isinstance(row, dict) else 'an asset'} is not cleared there")
        regions[code] = state
    rstatus = "FAIL" if "BLOCKED" in regions.values() else "PASS" if all(v == "ELIGIBLE" for v in regions.values()) else "HOLD"
    if rstatus != "PASS" and not ropen:
        ropen = ["an asset is not cleared in every active region (see assets.rights)"]
    gates.append(_gate("regions.eligibility", rstatus, [src, asrc, REPO + POLICY], ropen if rstatus != "PASS" else []))

    order = {g: i for i, g in enumerate(GATES)}
    gates.sort(key=lambda g: order[g["id"]])
    return {"schema": SCHEMA, "title": root.name,
            "film": {"path": film_rel, "sha256": film_sha, "bytes": film.stat().st_size},
            "verdict": verdict_of(gates, regions), "regions": regions, "gates": gates, "disclosure": disclosure,
            "attribution": attribution, "evidence_sha256": dict(sorted(reader.seen.items())),
            "tool": {"module": "eav.releasegate", "rules": RULES}}


def verdict_of(gates, regions) -> str:
    """FAIL if any gate fails; HOLD if any holds, a mandatory gate is absent or a region is not ELIGIBLE; else PASS."""
    by_id = {g.get("id"): g.get("status") for g in gates if isinstance(g, dict)}
    statuses = [by_id.get(g) for g in GATES]
    if "FAIL" in statuses:
        return "FAIL"
    if any(s != "PASS" for s in statuses) or not regions or any(v != "ELIGIBLE" for v in regions.values()):
        return "HOLD"
    return "PASS"


def decision_path(title_root, film_sha256) -> Path:
    return Path(title_root) / "release" / f"decision-{film_sha256[:12]}.json"


def decide(title_root, film_path, repo_root=None, now=None, write=True) -> dict:
    """Recompute every gate from the records and write the decision. Takes no status from its caller."""
    doc = _compute(title_root, film_path, repo_root)
    doc["decided_at"] = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    doc["decision_sha256"] = decision_sha256(doc)
    if write:
        out = decision_path(Path(title_root).resolve(), doc["film"]["sha256"])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


def verify_decision(decision_path, film_path, repo_root=None) -> dict:
    """{"ok", "verdict", "film_sha256", "reasons"}: ok only for a current PASS of the exact master at film_path.

    Pure: reads files, writes nothing, does not raise on bad content. The gates are recomputed from the records as they
    are now and must equal the document's, so a decision written or edited by hand, and one whose evidence changed, are
    refused."""
    out = {"ok": False, "verdict": None, "film_sha256": None, "reasons": []}
    try:
        path = Path(decision_path).resolve()
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        out["reasons"].append("the decision file is missing or not readable JSON")
        return out
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        out["reasons"].append(f"not a {SCHEMA} document")
        return out
    out["verdict"] = doc.get("verdict") if doc.get("verdict") in STATUSES else None
    try:
        if doc.get("decision_sha256") != decision_sha256(doc):
            out["reasons"].append("decision_sha256 does not match the document")
        if (doc.get("tool") or {}).get("rules") != RULES:
            out["reasons"].append("the decision was made under other rules; decide again")
        root = path.parent.parent
        current = _compute(root, film_path, repo_root)
        out["film_sha256"] = current["film"]["sha256"]
        if (doc.get("film") or {}).get("sha256") != current["film"]["sha256"]:
            out["reasons"].append("the film at film_path is not the master this decision is about")
        if doc.get("evidence_sha256") != current["evidence_sha256"]:
            out["reasons"].append("evidence changed since the decision (stale); decide again")
        if doc.get("regions") != current["regions"] or list(doc.get("regions") or {}) != list(current["regions"]):
            out["reasons"].append("the regions are not the publication policy's active regions as they are now")
        if doc.get("gates") != current["gates"] or [g.get("id") for g in doc.get("gates") or []] != list(GATES):
            out["reasons"].append("the gates are not what the records give now")
        if doc.get("verdict") != current["verdict"] or doc.get("verdict") != verdict_of(doc.get("gates") or [], doc.get("regions") or {}):
            out["reasons"].append("the verdict is not the one the gates and regions give")
        derived = {k: v for k, v in doc.items() if k not in ("decided_at", "decision_sha256")}
        if derived != current:                # every derived field: title, film, disclosure, attribution, tool, ...
            fields = sorted(k for k in set(derived) | set(current) if derived.get(k) != current.get(k))
            out["reasons"].append("the decision differs from what the records give now in: " + ", ".join(fields))
        if not isinstance(doc.get("decided_at"), str) or set(doc) != set(current) | {"decided_at", "decision_sha256"}:
            out["reasons"].append("the decision has missing or extra fields")
        if doc.get("verdict") != "PASS":
            out["reasons"].append(f"the verdict is {doc.get('verdict')}, not PASS")
    except Refused as e:
        out["reasons"].append(str(e))
    except Exception as e:                    # a verifier never raises on bad content: anything unexpected is a refusal
        out["reasons"].append(f"the decision cannot be verified ({type(e).__name__})")
    out["ok"] = not out["reasons"]
    return out


def add_parsers(sub) -> None:
    s = sub.add_parser("release-gate", help="the release decision of one master (PASS, HOLD or FAIL) recomputed from the "
                                            "title's records; writes release/decision-<12 hex>.json; never publishes")
    s.add_argument("--title-root", required=True, help="the title root (holds prove/, rights/, voice/)")
    s.add_argument("--film", required=True, help="the master file, inside the title root")
    s.add_argument("--verify", action="store_true", help="check the decision already on file instead of writing one")


def cmd(args) -> int:
    """Exit 0 only for PASS (and, with --verify, only for a current PASS of this exact file)."""
    try:
        if args.verify:
            film_sha = _sha_file(args.film)
            got = verify_decision(decision_path(Path(args.title_root).resolve(), film_sha), args.film)
            print(f"release decision for {film_sha[:12]}: {'current PASS' if got['ok'] else 'NOT a current PASS'}")
            for reason in got["reasons"]:
                print(f"  - {reason}")
            return 0 if got["ok"] else 1
        doc = decide(args.title_root, args.film)
    except (Refused, OSError) as e:
        print(f"STOP: {e}")
        return 2
    print(f"release decision for {doc['film']['sha256'][:12]}: {doc['verdict']} "
          f"({decision_path(Path(args.title_root), doc['film']['sha256']).as_posix()})")
    for g in doc["gates"]:
        print(f"  {g['status']:4} {g['id']}")
        for item in g["open"]:
            print(f"         - {item}")
    print("  regions: " + ", ".join(f"{k} {v}" for k, v in doc["regions"].items()))
    print("A PASS is not a publication: publishing needs the owner's release decision.")
    return 0 if doc["verdict"] == "PASS" else 1
