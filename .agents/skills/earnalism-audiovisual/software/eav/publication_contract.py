"""Private read-only helper for releasegate's EXISTING eleven gates, not another
verdict, ledger, controller, legal opinion or permission to publish. Combine its
contributions by worst status with baseline prove/releasegate; baseline human-only
requirements are never relaxed. No HTTP, subprocess, credentials or source writes.

API: evaluate(reader, film_sha, active_regions, now=None). Reader has path/note/json/
seen as in releasegate. now accepts an aware UTC datetime or ISO8601 UTC string.
DESIGN RULE FOR WORDING (rules 13): wording can only ADD a hold; no wording ever creates a PASS. A hedge or negative word
counts when ANY reading of the text shows it (see _readings); a false hold on an honest sentence is an accepted cost and is
fixed by rewording the record, never by an exemption. The one thing wording can take away is a phrase that stands inside
quotation marks in a review basis, in a sentence that only attributes it to the source (see _ATTRIBUTION), and is, word for
word, part of a captured third-party source (see verified_quotes). Rules 14: a word list can never be complete, so a PASS also
needs a person or independent reviewer to have read the exact wording it rests on (releasegate's wording_read_list).

Malformed inputs HOLD rather than raise; confirmed FAIL is not downgraded by later
malformation. Reader.seen bookkeeping is the only intentional mutation.

Input rights/publication-contract.json (eav.publication-contract/1) references:
- package: exactly video/audio/captions/thumbnail/title/description refs {path,sha256};
  video/audio carry measured duration_s; optional language/format/mime are preserved.
- metadata: a file ref (eav.publication-metadata/1) with film_sha256, role_sha256 for
  all four non-AV roles, artifact_metadata for stated dispatch attributes and
  destinations. Each destination has platform, account_id, visibility and payload.
  payload is the actual flat upload metadata: YouTube's exact eight youtube_release
  fields, not this evidence wrapper. Instagram caption spans explicitly identify
  title/description text; adapter-specific request validation is not invented here.
- inventory: a ref (eav.publication-inventory/1) binding film/package hashes, all used
  canonical ledger IDs/files/dependencies and six role roots. A role root must bind
  that final artifact's actual hash. Independent completeness review is mandatory.
- assets_record/script_clearance: hash-bound existing rights/assets.json and
  rights/script-clearance.json, which remain the authoritative licensing records.
  Rights approvals bind current asset/licence/scope hashes; licence_evidence records
  URL, issuer, fetched_at, full_text_verified and version. All named rights and all creation verifications are independent of the producer.
  Generated material binds
  effective terms and actual provider/model/version/plan/date/entitlement. Derived
  non-AI material needs tool/version/upstream creation provenance too. Joined model
  narration uses script_synthesised + creation (generation omitted): receipt pins the
  existing narration-master record; narration refs pin selection/timing/verification.
  Creation verification.narration_sha256 hashes those refs plus assembly=receipt.
  Every heard take in fixed voice/narration-verification.json has typed generator
  provenance and exactly one used voice row in the audio-role closure. More than
  one take, or a final audio artifact distinct from the sole take, requires its
  hash-bound master_assembly; its output is matched regardless of kind labels.
  This bounded adapter activates on that binding, creation.narration or an Earth
  narration-master receipt. AI voice ancestry is transitive; generic descendants
  retain their truthful generation/creation routes without Earth-specific schemas.
- source_record in existing clearance for PD/licensed adaptation: exact edition,
  language/translation, term and first-publication proof, AV basis, new-matter and
  illustrations dispositions, linked scope. Licensed translation needs documented
  translation AND audiovisual_adaptation actions. PD needs term evidence, not an
  invented permission grant. Original scripts use original_provenance with a
  creation/commission receipt and bound benchmark-attributes/no-copy comparison.
  Literature/mythology or a used book/translation requires this source route, or
  original_fiction with an independent script/source-bound no-prior-adaptation review.
- Context PASS decisions are independent and bind actual film/package hashes,
  communities_and_practices, reviewer_competence, findings and disposition.
  Cultural/religion review is mandatory for literary, mythic, historical or philosophical
  representation; child_safety.depicts_children is typed and child review cannot be
  waived for depicted children or a non-adult audience. Other N/A needs independent,
  candidate-bound applicability findings, competence and a concrete reason.
- Known AI or synthetic voice/music cannot have selected:false disclosure. The standing
  house rule requires containsSyntheticMedia:true for every YouTube payload.
- audio_provenance: eav.master-audio-extraction/1, actual input/output file hashes,
  decoded master/extracted PCM equality, measured sample/duration provenance and a
  bound extraction-verification decision; arbitrary separately supplied audio fails.
- acceptance_contract: hash-bound existing prove contract; explicit human-only
  requirements are honored. An independent person OR a capability-validated exact
  multimodal reviewer may review all six components with actual full AV coverage.
  Frame sampling or metrics cannot substitute for full playback/listening/analysis.
- ai_review_panel (owner sections CC and CT): a decision kind accepted only for the context reviews, the inventory
  completeness review and the final package review, never under a human-only contract. See _Check.review_panel.
- categories/editorial/context/policies/issues: dated hash-bound decisions and fresh
  authoritative policy-body receipts. The 30-day ceiling is an engineering bound,
  not a platform rule. N/A needs a reason and evidence. Assessment-only regional
  coverage yields HOLD globally; an evidenced incompatible licence limit FAILs.
- monitoring pins rights/publication-events.jsonl and an eav.publication-monitor/1
  receipt for every release-ready delivery, including private upload. It binds the
  exact film, payload hashes and event bytes, checked_at/valid_until, actual source
  receipts/limitations and evidenced recurring mechanism/cadence/next_due. Chained
  event rows reduce to the latest state per issue only after verification; lawful
  resolutions need their own proof. Root owns rollback checkpoint/event intake.

Decision shape: {status:PASS|HOLD|FAIL|N/A,by,at:UTC,evidence:[ref],open:[],reason}.
Final independent_review binds film/package/metadata_record hashes, all role hashes
and reviewed_payload_sha256 by platform:account. It must not be the producer. Model
reviewers additionally bind a validated eav.reviewer-capability/1 record supporting
full video/audio/image/text input, and actual full_video_analysis/full_audio_analysis.

Output has gates, evidence_sha256, earliest valid_until and publication containing
six verified artifacts, package_sha256, metadata_record_sha256 (wrapper file), targets
[{platform,channel_id,metadata_sha256}], distribution and payload_sha256_by_target.
metadata_sha256 ALWAYS hashes canonical actual destination.payload, never a wrapper;
applied restriction evidence binds that digest without a hash cycle. Sole-target
identity/digest is mirrored at top level; root selects a target for multiple targets.
The canonical hash matches youtube_release: sorted JSON, compact separators,
ensure_ascii=False, allow_nan=False. Package hash is canonical {role:actual SHA}.

See tests/test_publication_contract.py and references/release-compliance.md. These are expressly synthetic syntax probes,
not real permission, account status, reviewer capability or listening evidence. A
pure reader cannot authenticate attestations, discover hidden assets or establish
legal truth; those are required independently reviewed inputs, not inferred facts.
"""
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import html
import json
import math
from pathlib import Path
import posixpath
import re
import unicodedata
from urllib.parse import unquote, urlsplit

SCHEMA = "eav.publication-contract/1"
GATES = ("prove.verdict", "script.facts", "script.originality", "script.ownership",
         "assets.rights", "voice.licence", "music.licence", "sound.licence",
         "narration.verification", "regions.eligibility", "disclosure.attribution")
ROLES = ("video", "audio", "captions", "thumbnail", "title", "description")
METADATA_ROLES = ROLES[2:]
CATEGORIES = {"science", "hypothetical", "history", "literature", "philosophy", "mythology"}
REPRESENTATION = {"science": "facts_with_uncertainty", "hypothetical": "counterfactual_with_assumptions",
                  "history": "history_with_labelled_reconstruction", "literature": "fictional_adaptation",
                  "philosophy": "attributed_argument_or_interpretation", "mythology": "identified_tradition_or_retelling"}
CONTEXT = ("ethics", "privacy", "likeness", "cultural", "religion", "geography", "child_safety")
ASSET_KINDS = {"script", "book", "translation", "dataset", "image", "footage", "font", "model", "texture", "weights", "software", "voice", "music", "sound", "thumbnail", "metadata", "visual", "data"}
KIND_GATE = {"voice": "voice.licence", "music": "music.licence", "sound": "sound.licence"}
RANK = {"PASS": 0, "HOLD": 1, "FAIL": 2}
SHA = re.compile(r"^[0-9a-f]{64}$")
_REGION_SHAPE = re.compile(r"^[A-Z]{2}$")
# RC10-03: the 249 officially assigned ISO 3166-1 alpha-2 codes ("UK", "ZZ", "XK" and "EU" are not on it).
ISO_3166_ALPHA2 = frozenset("""AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ
CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR
GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP
KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ
NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW
SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ
UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW""".split())


class _Region:
    """A compiled-pattern look-alike: fullmatch is true for a two-capital-letter string that is an assigned ISO code."""
    @staticmethod
    def fullmatch(value):
        return _REGION_SHAPE.fullmatch(value) is not None and value in ISO_3166_ALPHA2


REGION = _Region()
MAX_POLICY_DAYS = 30


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None and dt.utcoffset() == timedelta(0) else None
    except (ValueError, TypeError, OverflowError):
        return None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _number(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


# Evidence the gate reads (rules 7). The control is an ALLOWLIST: a PASS exists only where a typed, registered, hash-bound
# review record says exactly PASS for exactly that item, that subject (script, asset, master, scope or narration, by sha256)
# and that title. A negative-word scan survives only as a tripwire, an extra refusal on registered records; it is not the
# control, because a list of bad words can always be walked round.
#
# REGISTERED SCHEMAS. Four, no more:
#   eav.release-review/1  the generic one, defined by `review_refusals` below. Top-level keys, exactly (an unknown key refuses):
#       schema, title_id, subject {kind, sha256}, item, verdict, reviewer, producer, reviewed_at, basis, evidence,
#       conditions, scope, quotations   (rules 10 REQUIRES the last three; a record without them holds)
#       (content_id_* items also carry master_sha256 and upload_identity, which no other item may carry).
#       conditions []  exactly empty for a PASS; each listed condition holds the item and is named in the hold.
#       scope      {territories: "worldwide" | sorted ISO 3166-1 alpha-2 list, uses: sorted subset of USES}; it must cover what
#                  the decision needs (needed_scope: the destinations' territories, the item's and the asset kind's uses).
#       quotations [{sha256, text}] text quoted verbatim from a cited file with that sha256; exempt from the hedge list only.
#       title_id   the title's declared id (rights/assets.json "title"), never the folder name.
#       subject    kind is one of REVIEW_KINDS and must be the kind the item is about (ITEM_KIND); sha256 is the 64-hex hash of
#                  the script file, the asset's bytes, the master film, the canonical scope (without its review) or the
#                  narration (the sha256 of the sorted take hashes with the script hash, see releasegate._narration_sha).
#       item       one of REVIEW_ITEMS; one record is one item.
#       verdict    exactly PASS, HOLD or FAIL, no surrounding whitespace; only PASS supports a PASS.
#       reviewer, producer  non-empty role identifiers (letters, digits, . _ : -), never a personal name; they must differ
#                  after case-folding and trimming. The gate cannot tell a role from a name that looks like one.
#       reviewed_at ISO date-time with a zone, not later than the decision's clock plus one day.
#       basis      non-empty text.
#       evidence   a non-empty list of {path, sha256}; each file exists and matches; one that is itself a registered record
#                  must say PASS for the same item (else the citing record is refused). Prose and unregistered files count
#                  for nothing; they are listed in unchecked_evidence.
#     A record keeps NO history inside itself: history belongs in a separate file the record cites by hash.
#   eav.ws-f-music-evidence/1, eav.script-originality-evidence-handoff/1, eav.official-regional-copyright-captures/2
#       the existing records, kept under their existing per-item checks (`_record_refusals`) and now also bound to the title.
# BINDING AND LOCATION (every registered record). The citing reference carries the record's sha256 and the file matches; the
# file lies under the title's own root or under @repo/production/audiovisual/compliance/ (resolved, no symlink, no traversal);
# title_id equals the id the title declares; it is at most 8 MiB and nests at most 64 deep; it parses without a duplicate key.
# LIMIT THAT REMAINS. The gate checks form, binding and consistency. It cannot prove that the named reviewer did the review,
# or that a role identifier is not somebody's alias. A PASS from this gate is not a clearance and not legal advice.
MUSIC_EVIDENCE = "eav.ws-f-music-evidence/1"
SCRIPT_EVIDENCE = "eav.script-originality-evidence-handoff/1"
REGION_EVIDENCE = "eav.official-regional-copyright-captures/2"
REVIEW_SCHEMA = "eav.release-review/1"
LEGACY_EVIDENCE = (MUSIC_EVIDENCE, SCRIPT_EVIDENCE, REGION_EVIDENCE)
KNOWN_EVIDENCE = LEGACY_EVIDENCE + (REVIEW_SCHEMA,)
REVIEW_KINDS = ("script", "asset", "master", "scope", "narration")
ITEM_KIND = {"ownership": "script", "factual_verification": "script", "editorial_approval": "script",
             "originality": "script", "legal_release": "script",
             "commercial_authorization": "asset", "third_party_risk": "asset", "exclusive_claims": "asset",
             "public_domain_status": "asset", "asset_rights": "asset",
             "content_id_youtube": "asset", "content_id_instagram": "asset",
             "content_id_not_applicable_youtube": "asset", "content_id_not_applicable_instagram": "asset",
             "monetisation_youtube": "asset", "monetisation_instagram": "asset",
             "scope": "scope", "disclosure": "master", "none_used": "master",
             "narration_hearing": "narration"}
# CR8-01: a contract decision that has no fixed item above is judged under an item DERIVED FROM ITS OWN LABEL
# ("decision-" + the label's slug). No generic item may support more than its own single decision, so there is no catch-all.
LABEL_PREFIX = "decision-"
LABEL_KINDS = ("master", "script")
REVIEW_ITEMS = tuple(ITEM_KIND)
# Rules 10 (CR10-02): what a review asserts is structured data. `conditions` (must be [] for a PASS), `scope` (what the review
# covers: territories and uses, which must cover what the decision needs) and `quotations` (text quoted verbatim from a bound
# source file, exempt from the hedge list only) are REQUIRED keys; any other key holds, so nothing can be said in a field the
# gate does not read. No real title had a review record before rules 10, so the schema may gain required fields.
_REVIEW_KEYS = ("schema", "title_id", "subject", "item", "verdict", "reviewer", "producer", "reviewed_at", "basis", "evidence",
                "conditions", "scope", "quotations")
# The closed set of `scope.uses`; each member is a use some gate item needs covered:
USES = ("commercial",        # every item: the film is published commercially (asset rights, script clearance, disclosure, master)
        "derivative",        # book and translation assets: the literary adaptation route needs adaptation rights
        "monetised",         # monetisation_<platform> items: the assessment that a destination may be monetised
        "redistribution",    # every asset rights item: platforms redistribute the film containing the asset
        "synchronisation")   # music and sound assets: the asset is synchronised to picture
SCOPE_KEYS = ("territories", "uses")
WORLDWIDE = "worldwide"
# CR10-07: `kind` on a decision block is read where the contract depends on it (independent(): person or multimodal_model; the
# geoblock capability: the platform's capability kind). Any other value on a block the gate reads holds.
DECISION_KINDS = ("person", "multimodal_model", "youtube_content_manager", "platform_confirmed_geoblock")
# AGENTS.md, owner sections CC and CT: an AI review panel stands where a person was asked for. It is not in DECISION_KINDS:
# only the callers that pass panel=True to independent() accept it.
PANEL_KIND = "ai_review_panel"
PANEL_DIRECTION = "CC+CT"
PANEL_AMENDMENTS = "@repo/docs/media-studio/OWNER_AMENDMENTS_20261223.md"
PANEL_SENTENCE = ("A rule, contract clause (frozen ones too), gate or tool step that asks for that is met by a validated "
                  "model check, measurements and an independent reviewer that did not make the work.")
PANEL_POLICY = "@repo/skills/earnalism-audiovisual/references/provider-spend-policy.json"
PANEL_LEDGER = "@repo/docs/media-studio/spend/provider-ledger.jsonl"
PANEL_IDENTITIES = "@repo/docs/media-studio/spend/gemini-review-identities.jsonl"   # records each finished result's hash
PANEL_RUBRIC = "@repo/skills/earnalism-audiovisual/references/ai-review-rubric.json"
PANEL_RUBRIC_SCHEMA = "eav.ai-review-rubric/1"
PANEL_MEASURES = "eav.master-measurements/1"
PANEL_SLACK_S = 0.5                                       # container padding allowed when spans are compared


def _asks_person(contract):
    """Any human-only mark that is not plainly absent or false bars an AI review panel (stricter than human_only)."""
    rows, more = contract.get("requirements"), contract.get("review_requirements")
    marks = [contract.get("human_only_review"), more.get("human_only") if isinstance(more, dict) else None]
    marks += [r.get("human_only") for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    return any(mark not in (None, False) for mark in marks)


def _ai_answer_refusals(rubric, mode, questions, result):
    """Why a result's answers and findings are not all favourable under the committed rubric; [] when they are."""
    out, answered = [], set()
    for a in result["items"]["answers"]:
        ident, ask = a["id"], questions.get(a["id"])
        answered.add(ident)
        entry = None
        for row in rubric.get("questions", []):
            if ask is None or row.get("id") != ident or row.get("modality") != mode:
                continue
            text = re.sub(r"\d+(?:\.\d+)?", "#", ask) if row.get("numbers_masked") is True else ask
            if hashlib.sha256(text.encode("utf-8")).hexdigest() == row.get("ask_sha256"):
                entry = row
        if entry is None:
            out.append(f"question {ident} is not in the committed rubric with this wording")
        elif a["answer"] != entry.get("favourable"):
            out.append(f"question {ident} answered {a['answer']}")
        elif "min_mark" in entry:
            mark = re.match(r"\s*mark:\s*(\d+(?:\.\d+)?)", str(a.get("note")))
            if not mark or not entry["min_mark"] <= float(mark.group(1)) <= 10:
                out.append(f"question {ident} mark is missing or under {entry['min_mark']}")
    if answered != set(questions):
        out.append("a question has no answer")
    if result["counts"]["finding_high"] != 0 or result["counts"]["finding_medium"] != 0:
        out.append("the review holds a medium or high finding")
    return out


def _covers(spans, duration):
    end = 0.0
    for a, b in sorted(spans):
        if a > end + PANEL_SLACK_S:
            return False
        end = max(end, b)
    return end >= duration - PANEL_SLACK_S
_ASSET_ITEMS = ("commercial_authorization", "third_party_risk", "exclusive_claims", "public_domain_status", "asset_rights")
_ROLE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,63}$")
_STEM_DECISIONS = ("commercial_authorization", "third_party_risk")
MIN_REVIEW_DATE = datetime(2026, 1, 1, tzinfo=timezone.utc)     # CR8-12: no review is older than the programme
REVIEW_SKEW = timedelta(minutes=5)                              # CR8-12: nor more than five minutes ahead of the clock
HEDGES = ("awaiting", "not yet", "subject to", "provisional", "pending", "to be confirmed", "tbc", "unverified", "assumed", "draft",
          # CR9-02: ordinary qualifiers and conditional openers (a phrase is matched as whole tokens)
          "on condition", "in progress", "to follow", "not confirmed", "no reply", "applied for", "should be", "yet to",
          "once", "until", "unless", "if", "tba", "wip")
# RC11-04: not the bare word "due" (due diligence, no fee is due, the credit is due to ...), but a due date as a future step; these
# are phrases on the token stream, so separators and case do not defeat them (next_due: counsel sign-off).
HEDGE_DUE_PHRASES = ("next due", "due by", "due on", "due date", "falls due", "is due to be",
                     # RC12-04: unpaid and future "due"; "due to" stays out, since honest credits use it
                     "fee due", "licence fee due", "payment due", "due before", "due in", "due for", "becomes due", "overdue",
                     "sign off due",
                     "due counsel", "due to counsel")
# CR9-02: and word stems (a token that STARTS with one is a hedge: awaits, unconfirmed, uncleared, tentatively, expected, ...).
HEDGE_STEMS = ("await", "unconfirm", "unclear", "tentativ", "prelim", "interim", "presum", "believ", "outstand", "expect",
               "assum", "unverif", "provisional", "likel", "draft", "pending")
MAX_EVIDENCE_BYTES = 8 * 1024 * 1024
MAX_DEPTH = 64
REPO_COMPLIANCE = "@repo/production/audiovisual/compliance/"

# The tripwire. Matched as whole tokens anywhere in a normalised string (NFKC, format and control characters removed, case
# folded, space/underscore/hyphen one separator), keys as well as values.
NEGATIVE_PREFIXES = ("HOLD", "FAIL", "NOT_SCANNED", "UNKNOWN", "NOT_ESTABLISHED", "PENDING", "NOT_CLEARANCE",
                     "NOT_CAPTURED", "NOT_CLEARED", "INSUFFICIENT", "BLOCKED", "REJECTED", "DENIED", "TBD", "DRAFT",
                     "WITHHELD", "CONDITIONAL", "PARTIAL", "UNRESOLVED", "OPEN_ISSUE")
STATUS_KEYS = ("status", "verdict", "cleared", "clearance", "approved", "passed", "eligible", "checked")
_CONFUSABLE = str.maketrans({"\u0410": "a", "\u0412": "b", "\u0415": "e", "\u041a": "k", "\u041c": "m", "\u041d": "h",
                             "\u041e": "o", "\u0420": "p", "\u0421": "c", "\u0422": "t", "\u0425": "x", "\u0430": "a",
                             "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0443": "y", "\u0445": "x",
                             "\u0456": "i", "\u0391": "a", "\u0392": "b", "\u0395": "e", "\u0397": "h", "\u0399": "i",
                             "\u039a": "k", "\u039c": "m", "\u039d": "n", "\u039f": "o", "\u03a1": "p", "\u03a4": "t",
                             "\u03bf": "o",
                             # small capitals and Cherokee letters that draw the same capitals (CR8-11)
                             "\u029c": "h", "\u1d0f": "o", "\u029f": "l", "\u1d05": "d", "\u1d00": "a", "\u0262": "g",
                             "\u026a": "i", "\u1d18": "p", "\u1d07": "e", "\u0274": "n", "\u1d1b": "t", "\u0280": "r",
                             "\ua730": "f", "\ua731": "s", "\u1d1c": "u", "\u1d0d": "m", "\u1d0b": "k", "\u1d21": "w",
                             "\u1d04": "c", "\u1d0a": "j", "\u0299": "b", "\u1d22": "z",
                             "\u13bb": "h", "\u13be": "o", "\u13de": "l", "\u13a0": "d", "\u13aa": "a", "\u13a2": "r",
                             "\u13d2": "p", "\u13cb": "s", "\u13a1": "r", "\u13b1": "g", "\u13a5": "i", "\u13ac": "e",
                             "\u13da": "t", "\u13df": "c", "\u13b3": "w", "\u13d4": "n"})


_WORD_BOUNDARY = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])")


def _tokens(text, words=False):
    """Whole tokens of a normalised string. `words` (RC11-02): also split at a case change (subjectToCounsel, HTTPResponse) and
    at a letter-digit boundary (subject2counsel); every scan for hedge or negative words reads words, while the slugs of
    labels and status keys keep the unsplit tokens."""
    text = unicodedata.normalize("NFKC", text)
    text = unicodedata.normalize("NFKD", text)                       # CR8-11: and with combining marks stripped
    text = "".join(c for c in text if unicodedata.category(c) not in ("Cf", "Cc", "Mn", "Me") or c in " \t\n")
    if words:
        text = _WORD_BOUNDARY.sub(" ", text)
    text = text.translate(_CONFUSABLE).casefold()
    toks = [t for t in re.split(r"[^0-9a-z]+", text) if t]
    return ["to" if set(t) == {"2"} else t for t in toks] if words else toks  # subject2counsel: a lone 2 is read as "to"


# Rules 14 (L2): plain refusals, add-only. They apply wherever a negative word applies, quotation or not.
REFUSALS = ("revoked", "refused", "declined", "disputed", "not reviewed", "not held", "no licence has been",
            "no license has been", "licence expired", "license expired", "permission required",
            "permission to be obtained", "non commercial use only", "noncommercial use only", "editorial use only",
            "clearance failed", "cannot be used", "could not confirm", "partially cleared",
            "licence was terminated", "license was terminated", "licence has been terminated", "license has been terminated",
            "licence terminated", "license terminated", "licence withdrawn", "license withdrawn", "licence was withdrawn",
            "license was withdrawn", "withdrew the licence", "withdrew the license", "permission withdrawn",
            "permission was withdrawn", "licence cancelled", "license canceled", "licence was cancelled",
            "license was canceled", "personal use only", "commercial use is forbidden", "commercial use is prohibited",
            "commercial use forbidden", "commercial use prohibited", "do not publish", "no right to use",
            "no permission was obtained")
# Rules 14 (L2): further qualifiers, add-only; a verbatim attributed quotation may carry them, as with the hedges above.
HEDGES_14 = ("waiting for", "under review", "contingent", "dependent on", "depends on", "when counsel", "needs counsel",
             "provided that counsel", "provided counsel", "will be confirmed", "counsel no", "todo")
# Rules 14 (L2): a key that carries one of these, with a truthy value, is a refusal however the value is written
REFUSAL_KEY_STEMS = ("refus", "revok", "denied", "dispute")
# Rules 14 (RC14-05): "expired" refuses unless the sentence speaks of copyright, patent or public-domain protection and of no
# licence, permission or other grant ("the copyright term has expired" is the public-domain fact; the reader still sees it).
_GRANT_WORDS = frozenset(("licence", "license", "licences", "licenses", "permission", "permissions", "grant", "grants",
                          "consent", "consents", "clearance", "clearances", "right", "rights", "agreement", "assignment",
                          "authorisation", "authorization", "subscription", "waiver", "release", "contract"))
_PUBLIC_DOMAIN = (" copyright ", " copyrights ", " copy right ", " patent ", " patents ", " public domain ",
                  " term of protection ")
_EXPIRY_SENTENCE = re.compile(r"(?<=[.!?;])\s+|(?:\r\n?|\n)\s*(?:\r\n?|\n)")
# Rules 14 (RC14-04): a permission flag that says no is a refusal however the rest of the record reads
_PERMISSION_KEY = re.compile(
    r"(?:(?:allows?|permits?|may|can|is)_)?(?:commercial(?:_uses?)?|monetis\w*|monetiz\w*|redistribut\w*|sync|synchronisation|"
    r"synchronization|derivatives?|derivative_works|sublicens\w*|sublicenc\w*)(?:_(?:allowed|permitted|granted|licensed|ok))?"
    r"|(?:territor(?:y|ies)|regions?)_(?:permitted|allowed|licensed|cleared)|(?:permitted|allowed)_(?:territor(?:y|ies)|regions?)")
_REFUSING_VALUES = frozenset(("no", "false", "none", "0", "forbidden", "prohibited", "denied", "not permitted",
                              "not allowed", "not_permitted", "not_allowed", "refused"))

_PHRASES = tuple(tuple(_tokens(w)) for w in NEGATIVE_PREFIXES)
_REFUSAL_PHRASES = tuple(tuple(_tokens(w)) for w in REFUSALS)
_HEDGE_PHRASES = tuple(tuple(_tokens(w)) for w in HEDGES + HEDGE_DUE_PHRASES + HEDGES_14)


# RC12-02: after a run of two or more capitals, before lower-case letters (SUBJECTto, IFapproved, DRAFTv2)
_CAPS_RUN = re.compile(r"(?<=[A-Z]{2})(?=[a-z])")
_HYPHEN_JOIN = re.compile(r"(?<=[^\W\d_])[-\u2010\u2011](?=[^\W\d_])")          # CR8-11: sub-ject, pen-ding
# RC12-07: the same look-alikes as _CONFUSABLE, keeping the case so that a join drawn with them still shows its boundaries
_CONFUSABLE_CASED = {k: (v.upper() if chr(k).isupper() else v) for k, v in _CONFUSABLE.items()}
# rules 14 (L4)
_CONFUSABLE_CASED.update(str.maketrans({"\u0455": "s", "\u0405": "S", "\u0458": "j", "\u0408": "J", "\u0570": "h"}))
_WRAP_JOIN = re.compile(r"(?<=[^\W\d_])[-\u2010-\u2015][ \t]*(?:\r\n?|\n)\s*(?=[^\W\d_])")        # "sub-" + line break + "ject"
_ANY_JOIN = re.compile(r"(?<=[^\W\d_])[-\u2010-\u2015_](?=[^\W\d_])")
_DOTTED = re.compile(r"(?<![^\W_])(?:[^\W\d_]\.[ \t]?){2,}(?:[^\W\d_](?![^\W_]))?")            # T.B.C., t.b.d
_SPACED = re.compile(r"(?<![^\W_])(?:[^\W\d_] ){2,}[^\W\d_](?![^\W_])")                        # H O L D
_MARKUP = re.compile(r"<[^<>]{0,80}>|\*+")
_DIGIT_WORD = re.compile(r"[^\W_]+")


def _digits_as_letters(text, one):
    """Rules 14 (L4): 0, 1, 3 and 5 read as letters, only inside a word with two letters or more that is not all hex."""
    table = str.maketrans({"0": "o", "1": one, "3": "e", "5": "s"})
    return _DIGIT_WORD.sub(lambda m: m.group().translate(table) if sum(c.isalpha() for c in m.group()) > 1
                           and m.group().strip("0123456789abcdefABCDEF") else m.group(), text)       # a hash is not a word


def _fold(text, joiner):
    """NFKC, invisible format and control characters replaced by `joiner`, combining marks dropped, look-alikes to Latin."""
    text = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", text))
    text = "".join(joiner if unicodedata.category(c) in ("Cf", "Cc") and c not in " \t\n\r" else c
                   for c in text if unicodedata.category(c) not in ("Mn", "Me"))
    return text.translate(_CONFUSABLE_CASED)


def _sources(text):
    """The written text and every folding of it. Each can only add a reading."""
    bare = _fold(text, "")
    out = [text, bare, _fold(text, " "), bare.replace("\r", " "), _HYPHEN_JOIN.sub("", bare), _WRAP_JOIN.sub("", bare),
           _ANY_JOIN.sub("", _WRAP_JOIN.sub("", bare)), _MARKUP.sub("", html.unescape(bare)),
           _DOTTED.sub(lambda m: re.sub(r"[. \t]", "", m.group()) + " ", bare),
           _SPACED.sub(lambda m: m.group().replace(" ", ""), bare)]
    out += [_digits_as_letters(bare, "l"), _digits_as_letters(bare, "i")]
    return dict.fromkeys(out)


@lru_cache(maxsize=8192)
def _readings(text):
    """RC12-01: every reading of a text that a hedge or negative word may be found in; a match in ANY of them counts, so a
    new reading can only add a hold. Unsplit tokens (rules 11), split at case changes and digits (rules 12), split after a
    run of capitals, each of every source (rules 14: line-break hyphens, dotted and spaced letters, markup, digits)."""
    seen = {}
    for source in _sources(text):
        for toks in (_tokens(source), _tokens(source, words=True), _tokens(_CAPS_RUN.sub(" ", source), words=True)):
            seen[" " + " ".join(toks) + " "] = None
    return tuple(seen)                          # each reading as one spaced string, so a phrase is a substring search


def _phrase_in(text, phrases):
    """A phrase as whole tokens in any reading; rules 14 (L4): a phrase of several words also when its words are glued
    (equal to a token, or inside one when the glued phrase is eight letters or more: SUBJECTTOCOUNSEL, NOTCLEARED)."""
    lines = _readings(text)
    if any(" " + " ".join(p) + " " in line for line in lines for p in phrases):
        return True
    glued = ["".join(p) for p in phrases if len(p) > 1]
    if not glued:
        return False
    tokens = {t for line in lines for t in line.split()}
    return any(g in tokens for g in glued) or any(len(g) >= 8 and g in t for t in tokens for g in glued)


def _expiry_in(text):
    def said(line):
        return any(t.endswith("expired") and not t.endswith("unexpired") for t in line.split())
    if not any(said(line) for line in _readings(text)):
        return False
    found = False
    for sentence in _EXPIRY_SENTENCE.split(text):
        lines = _readings(sentence)
        if not any(said(line) for line in lines):
            continue
        found = True
        if any(_GRANT_WORDS & set(line.split()) for line in lines) or \
                not any(w in line for line in lines for w in _PUBLIC_DOMAIN):
            return True
    return not found                             # a spelling that no single sentence shows


def _negative_in_r14(text):
    return _phrase_in(text, _PHRASES + _REFUSAL_PHRASES) or _expiry_in(text)


# ---- RULES 13 READINGS, KEPT -------------------------------------------------------------------------------------------
# Rules 14 is monotone by construction: the functions below are the rules 13 ones as committed (renamed *_r13; a test pins
# their source), each wording check is the OR of them and of the rules 14 reading, and so rules 14 can only add a hold.
# Do not edit them: change a rules 14 function instead.
_CONFUSABLE_CASED_R13 = {k: (v.upper() if chr(k).isupper() else v) for k, v in _CONFUSABLE.items()}


def _tokens_r13(text, words=False):
    """Whole tokens of a normalised string. `words` (RC11-02): also split at a case change (subjectToCounsel, HTTPResponse) and
    at a letter-digit boundary (subject2counsel); every scan for hedge or negative words reads words, while the slugs of
    labels and status keys keep the unsplit tokens."""
    text = unicodedata.normalize("NFKC", text)
    text = unicodedata.normalize("NFKD", text)                       # CR8-11: and with combining marks stripped
    text = "".join(c for c in text if unicodedata.category(c) not in ("Cf", "Cc", "Mn", "Me") or c in " \t\n")
    if words:
        text = _WORD_BOUNDARY.sub(" ", text)
    text = text.translate(_CONFUSABLE).casefold()
    toks = [t for t in re.split(r"[^0-9a-z]+", text) if t]
    return ["to" if t == "2" else t for t in toks] if words else toks        # subject2counsel: a lone 2 is read as "to"


_HEDGE_PHRASES_R13 = tuple(tuple(_tokens_r13(w)) for w in HEDGES + HEDGE_DUE_PHRASES)


def _fold_r13(text, joiner):
    """NFKC, invisible format and control characters replaced by `joiner`, combining marks dropped, look-alikes to Latin."""
    text = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", text))
    text = "".join(joiner if unicodedata.category(c) in ("Cf", "Cc") and c not in " \t\n" else c
                   for c in text if unicodedata.category(c) not in ("Mn", "Me"))
    return text.translate(_CONFUSABLE_CASED_R13)


@lru_cache(maxsize=8192)
def _readings_r13(text):
    """RC12-01: every reading of a text that a hedge or negative word may be found in; a match in ANY of them counts, so a
    new reading can only add a hold. Unsplit tokens (rules 11), split at case changes and digits (rules 12), split after a
    run of capitals, each of the text as written and folded (invisible characters removed, or read as spaces)."""
    seen = {}
    for source in dict.fromkeys((text, _fold_r13(text, ""), _fold_r13(text, " "), _HYPHEN_JOIN.sub("", _fold_r13(text, "")))):
        for toks in (_tokens_r13(source), _tokens_r13(source, words=True), _tokens_r13(_CAPS_RUN.sub(" ", source), words=True)):
            seen[" " + " ".join(toks) + " "] = None
    return tuple(seen)                          # each reading as one spaced string, so a phrase is a substring search


def _phrase_in_r13(text, phrases):
    return any(" " + " ".join(p) + " " in line for line in _readings_r13(text) for p in phrases)


def _negative_in_r13(text):
    return _phrase_in_r13(text, _PHRASES)


def _has_hedge_r13(text):
    return _phrase_in_r13(text, _HEDGE_PHRASES_R13) or any(" " + stem in line for line in _readings_r13(text) for stem in HEDGE_STEMS)


def _hedged_r13(text, quotes=()):
    """CR8-03, CR9-02, CR10-08, RC10-02: text that qualifies its own verdict (awaiting, not yet, subject to, provisional, once,
    until, if, expected, presumed, in progress, TBA, ...; whole tokens, phrases and word stems, in any reading) is not a
    PASS. The negative words always apply. `quotes` is only for the captured source file a quotation was taken from (a
    review basis goes through _basis_hedged). No field name is exempt in a value. "once" meaning one time is not
    special-cased: reword it. A false HOLD on honest text is the accepted cost."""
    if not isinstance(text, str):
        return False
    if _negative_in_r13(text) or _has_hedge_r13(_strip_for_hedge(text, quotes)):
        return True
    if not quotes:
        return False
    spaced = "".join(" " if unicodedata.category(c) == "Cf" else c for c in text)      # RC12-07: flat() drops them
    return spaced != text and _has_hedge_r13(_strip_for_hedge(spaced, quotes))


def _basis_hedged_r13(text, quotes=()):
    """RC12-03: _hedged for a review basis. A verified quotation exempts wording only where the whole quoted passage stands
    inside quotation marks; the same words outside the marks, or a hedge that starts outside and runs into them, holds."""
    if not isinstance(text, str):
        return False
    if _negative_in_r13(text):
        return True
    if not quotes:
        return _has_hedge_r13(text)
    allowed = {q.rstrip(" .,;:") for q in quotes}       # the text is not flattened: invisible joins must still be read
    out, last = [], 0
    for m in _QUOTED.finditer(text):
        inner = flat(next(g for g in m.groups() if g is not None))
        if inner.rstrip(" .,;:") not in allowed:
            continue
        before, words = text[:m.start()].split()[-4:], inner.split()
        after = text[m.end():].split()[:4]
        for left, right in ((" ".join(before), " ".join(words[:4])), (" ".join(words[-4:]), " ".join(after))):
            if _has_hedge_r13(left + " " + right) and not _has_hedge_r13(left) and not _has_hedge_r13(right):
                return True                                                   # a hedge straddles the quotation mark
        out.append(text[last:m.start()])
        last = m.end()
    out.append(text[last:])
    return _has_hedge_r13(" . ".join(out))


def _negative_in_path_r13(text):
    """CR10-03: the negative words in a path- or URL-shaped value (everything but DRAFT, which file names often carry)."""
    return _phrase_in_r13(text, tuple(p for p in _PHRASES if p != ("draft",)))


# field names the gate and the contract read. RC10-02: exempt from the hedge list ONLY as a key of a JSON object whose schema the
# gate knows; in a value, or as a key of any other file, an identifier is split on "_" and read as words.
FIELD_NAMES = frozenset(_REVIEW_KEYS) | frozenset((
    "valid_until", "valid_from", "fetched_at", "revalidated_at", "read_at", "licence_read_at", "revalidate_within_days",
    "next_due", "checked_at", "performed_at", "source_url", "licence_evidence", "master_sha256", "upload_identity",
    "reviewed_at", "asset_sha256", "licence_sha256", "script_sha256", "rights_scope_sha256", "clause_sha256"))


def flat(text):
    """Text as compared for quotations and licence pages: NFKC, format characters (soft hyphens, zero-width) dropped, runs of
    white space one space, trimmed."""
    text = unicodedata.normalize("NFKC", text if isinstance(text, str) else "")
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return re.sub(r"\s+", " ", text).strip()


def _strip_for_hedge(text, quotes=()):
    """Text with verified quotations taken out (they are not matched by the hedge list). RC10-02: nothing else is taken
    out: an identifier in a value is split on "_" and "-" by the tokenizer and read as ordinary words."""
    text = flat(text) if quotes else text
    for q in sorted(quotes, key=len, reverse=True):
        text = text.replace(q, " ")
    return text


def _has_hedge(text):
    return _phrase_in(text, _HEDGE_PHRASES) or any(" " + stem in line for line in _readings(text) for stem in HEDGE_STEMS)


def _hedged_r14(text, quotes=()):
    """CR8-03, CR9-02, CR10-08, RC10-02: text that qualifies its own verdict (awaiting, not yet, subject to, provisional, once,
    until, if, expected, presumed, in progress, TBA, ...; whole tokens, phrases and word stems, in any reading) is not a
    PASS. The negative words always apply. `quotes` is only for the captured source file a quotation was taken from (a
    review basis goes through _basis_hedged). No field name is exempt in a value. "once" meaning one time is not
    special-cased: reword it. A false HOLD on honest text is the accepted cost."""
    if not isinstance(text, str):
        return False
    if _negative_in(text) or _has_hedge(_strip_for_hedge(text, quotes)):
        return True
    if not quotes:
        return False
    spaced = "".join(" " if unicodedata.category(c) == "Cf" else c for c in text)      # RC12-07: flat() drops them
    return spaced != text and _has_hedge(_strip_for_hedge(spaced, quotes))


_QUOTED = re.compile(r'"([^"]*)"|\u201c([^\u201d]*)\u201d|\u2018([^\u2019]*)\u2019|\u00ab([^\u00bb]*)\u00bb')


# Rules 14 (L1): the only sentence in which a quotation is exempt. Nothing but the attribution may stand before the opening
# mark, and nothing but closing punctuation after the closing mark.
_ATTRIBUTION = re.compile(
    r"(?:(?:section|clause) [0-9A-Za-z.()]{1,8} of )?the (?:captured )?(?:licen[cs]e|licensor|source|page|terms|publisher|"
    r"rights holder)(?:['\u2019]s (?:own )?(?:page|terms|words))? (?:says?|states?|reads?|provides?|writes|wrote)\s?[:,]?",
    re.IGNORECASE)
_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+|\n\s*\n")


def _attributed(text, m, inner):
    lead = flat(_SENTENCE_END.split(text[:m.start()])[-1])
    if not _ATTRIBUTION.fullmatch(lead):
        return False
    tail = text[m.end():]
    if inner.endswith((".", "!", "?")) and (not tail or tail[0].isspace()):
        return True
    return re.match(r"\s*(?:[.!?;](?:\s|$)|$)", tail) is not None


def _basis_hedged_r14(text, quotes=()):
    """RC12-03 and L1: _hedged for a review basis. A verified quotation exempts wording only where the whole quoted passage
    stands inside quotation marks in a sentence that does no more than attribute it to the source ("The licence says
    "..."."). A reviewer's own condition cannot meet this: the sentence has no room for a word of the reviewer's beyond the
    closed attribution words, and the quoted words are a third party's, verbatim. Every verified quotation is also emitted in
    the decision and read by a person (releasegate, wording read)."""
    if not isinstance(text, str):
        return False
    if _negative_in(text):
        return True
    if not quotes:
        return _has_hedge(text)
    allowed = {q.rstrip(" .,;:") for q in quotes}       # the text is not flattened: invisible joins must still be read
    out, last = [], 0
    for m in _QUOTED.finditer(text):
        inner = flat(next(g for g in m.groups() if g is not None))
        if inner.rstrip(" .,;:") not in allowed or not _attributed(text, m, inner):
            continue
        out.append(text[last:m.start()])
        last = m.end()
    out.append(text[last:])
    return _has_hedge(" . ".join(out))


def _negative_in_path_r14(text):
    """CR10-03: the negative words in a path- or URL-shaped value (everything but DRAFT, which file names often carry)."""
    return _phrase_in(text, tuple(p for p in _PHRASES if p != ("draft",)))


def _negative_in(text):
    return _negative_in_r13(text) or _negative_in_r14(text)


def _hedged(text, quotes=(), quotes13=None):
    """EITHER reading holds. `quotes13`: what rules 13 exempted (every verbatim quotation); `quotes`: whole sentences only."""
    return _hedged_r13(text, quotes if quotes13 is None else quotes13) or _hedged_r14(text, quotes)


def _basis_hedged(text, quotes=(), quotes13=None):
    return _basis_hedged_r13(text, quotes if quotes13 is None else quotes13) or _basis_hedged_r14(text, quotes)


def negative_in_path(text):
    return _negative_in_path_r13(text) or _negative_in_path_r14(text)


def label_item(label):
    """The item a contract decision is judged under: derived from its own label, nothing more general."""
    return LABEL_PREFIX + "-".join(_tokens(label if isinstance(label, str) else "")) if _text(label) else None


def _says_pass(value):
    """A status is PASS only when it is exactly PASS (surrounding whitespace aside); no prefix, suffix or qualifier counts."""
    return isinstance(value, str) and value.strip() == "PASS"


def _strict_pairs(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key " + repr(next(k for k in keys if keys.count(k) > 1)))
    return dict(pairs)


def _no_constant(name):
    raise ValueError("the non-JSON constant " + name)


def _depth(node):
    """The nesting depth of a parsed document, counted iteratively."""
    deepest, stack = 0, [(node, 1)]
    while stack:
        cur, d = stack.pop()
        if isinstance(cur, (dict, list)):
            deepest = max(deepest, d)
            stack.extend((v, d + 1) for v in (cur.values() if isinstance(cur, dict) else cur))
    return deepest


def _strict_json(text):
    doc = json.loads(text, object_pairs_hook=_strict_pairs, parse_constant=_no_constant)
    if _depth(doc) > MAX_DEPTH:
        raise ValueError(f"nested deeper than {MAX_DEPTH} levels")
    return doc


def _refusal_key(key):
    return any(stem in line for line in _readings(key) for stem in REFUSAL_KEY_STEMS) or _expiry_in(key.replace("_", " "))


def _permission_refused(key, value):
    """RC14-04: a permission key (_PERMISSION_KEY) with a falsy or refusing scalar value."""
    if isinstance(value, (dict, list)) or not (value is None or value is False or value == 0 or value == "" or
                                               isinstance(value, str) and flat(value).casefold().rstrip(" .") in _REFUSING_VALUES):
        return False
    return any(_PERMISSION_KEY.fullmatch("_".join(line.split())) for line in _readings(key))


_QUOTE_PATH = re.compile(r"/quotations\[\d+\]/text")


def _qualifies(cur, path, known, quotes, basis, hedged):
    """A string of a scanned record, judged by one rule set's `basis` and `hedged` with the quotations that rule set exempts."""
    if known and path == "/basis":
        return basis(cur, quotes)
    if known and _QUOTE_PATH.fullmatch(path) and flat(cur) in quotes:       # the declared, verified text
        return False
    return hedged(cur, () if known else quotes)


def tripwire(node, hedge=False, quotes=(), quotes13=None):
    """Why a registered record trips the extra scan: [(key path, why)]. Iterative; over MAX_DEPTH is itself a refusal.
    `hedge` (CR9-01): a string that qualifies itself (see `_hedged`) trips as well, for evidence a PASS vouches for."""
    out, stack = [], [(node, "", 0)]
    known = isinstance(node, dict) and node.get("schema") in KNOWN_EVIDENCE      # RC10-02: only a known schema's own keys
    while stack:
        cur, path, depth = stack.pop()
        if depth > MAX_DEPTH:
            out.append((path or "/", f"nested deeper than {MAX_DEPTH}"))
            continue
        if isinstance(cur, dict):
            for key, value in cur.items():
                where = f"{path}/{key}"
                if isinstance(key, str) and value and _refusal_key(key):              # rules 14 (L2): {"licence_refused": true}
                    out.append((where, f"the key {key!r} records a refusal"))
                elif isinstance(key, str) and _permission_refused(key, value):
                    out.append((where, f"the permission {key!r} is {value!r}"))
                elif isinstance(key, str) and _negative_in(key):
                    out.append((where, f"the key {key!r} is a negative word"))
                elif hedge and isinstance(key, str) and not (known and key in FIELD_NAMES) and _hedged(key):
                    out.append((where, f"the key {key!r} qualifies itself (not a registered field name of a known record)"))
                if isinstance(key, str) and "_".join(_tokens(key)) in STATUS_KEYS \
                        and (value is None or value is False or (type(value) is int and value == 0)):
                    out.append((where, f"{key} is {value!r}"))
                stack.append((value, where, depth + 1))
        elif isinstance(cur, list):
            if len(cur) > 1 and all(isinstance(x, str) and len(x) == 1 for x in cur) and _negative_in("".join(cur)):
                out.append((path or "/", "a negative word spelt out in a list"))
            for i, value in enumerate(cur):
                stack.append((value, f"{path}[{i}]", depth + 1))
        elif isinstance(cur, str) and _negative_in(cur):
            out.append((path or "/", f"says {cur!r}"))
        elif hedge and isinstance(cur, str) and (
                _qualifies(cur, path, known, quotes if quotes13 is None else quotes13, _basis_hedged_r13, _hedged_r13)
                or _qualifies(cur, path, known, quotes, _basis_hedged_r14, _hedged_r14)):
            out.append((path or "/", f"qualifies itself ({cur[:60]!r})"))
    return out


def status_refusals(node):
    """CR8-03: a status-like key in evidence a PASS vouches for must say exactly PASS (a boolean true is allowed). Iterative."""
    out, stack = [], [(node, "", 0)]
    while stack:
        cur, path, depth = stack.pop()
        if depth > MAX_DEPTH:
            out.append((path or "/", f"nested deeper than {MAX_DEPTH}"))
            continue
        if isinstance(cur, dict):
            for key, value in cur.items():
                where = f"{path}/{key}"
                if isinstance(key, str) and "_".join(_tokens(key)) in STATUS_KEYS and isinstance(value, str) and not _says_pass(value):
                    out.append((where, f"{key} says {value!r}, not PASS"))
                stack.append((value, where, depth + 1))
        elif isinstance(cur, list):
            stack.extend((v, f"{path}[{i}]", depth + 1) for i, v in enumerate(cur))
    return out


def _looks_json(text):
    return text.lstrip()[:1] in ("{", "[")


def _read_cited(reader, ref):
    """(rel, sha, document-or-None, refusals, is_json_like). Reads one evidence reference; never raises."""
    rel = ref.get("path") if isinstance(ref, dict) else ref
    if not isinstance(rel, str):
        return None, None, None, [], False
    p = reader.path(rel)
    if p is None:
        return rel, None, None, [], False          # a missing file is reported by the existence check
    try:
        if p.stat().st_size > MAX_EVIDENCE_BYTES:
            return rel, None, None, [f"evidence {rel} is larger than {MAX_EVIDENCE_BYTES} bytes, so its status cannot be read"], True
        raw = p.read_bytes()
    except OSError:
        return rel, None, None, [f"evidence {rel} is unreadable"], False
    digest = hashlib.sha256(raw).hexdigest()
    if reader.seen.get(rel) not in (None, digest):
        return rel, digest, None, [f"evidence {rel} changed while it was being read"], False
    name = rel.lower()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:                          # another encoding of a JSON-looking file is as unreadable to the gate as a bad parse
            other = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("latin-1")
        except UnicodeDecodeError:
            other = ""
        bad = name.endswith((".json", ".jsonl")) or _looks_json(other)
        return rel, digest, None, ([f"evidence {rel} is a JSON file that is not UTF-8, so its status cannot be read"] if bad else []), bad
    like = name.endswith((".json", ".jsonl")) or _looks_json(text)
    if not like:
        return rel, digest, None, [], False
    try:
        if name.endswith(".jsonl"):
            lines = [_strict_json(line) for line in text.splitlines() if line.strip()]
            return rel, digest, lines, [], True
        return rel, digest, _strict_json(text), [], True
    except (ValueError, RecursionError) as exc:
        return rel, digest, None, [f"evidence {rel} looks like JSON but cannot be parsed ({type(exc).__name__}: {exc}), so its status cannot be read"], True


def _located(reader, rel):
    """Why `rel` may not hold a registered record; None when it may (under the title root or the compliance folder)."""
    if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in Path(rel).parts or "\\" in rel:
        return "its path is not a plain relative path"
    if rel.startswith("@repo/"):
        if not rel.startswith(REPO_COMPLIANCE):
            return "it lies outside the title's own root and outside production/audiovisual/compliance/"
        base = getattr(reader, "repo", None)
        parts = Path(rel[len("@repo/"):]).parts
    else:
        base, parts = getattr(reader, "root", None), Path(rel).parts
    if base is None:
        return "its location cannot be resolved"
    if parts and parts[0] == "media" and not rel.startswith("@repo/"):
        return "it lies under the title's media/ folder"
    cur = Path(base)
    for part in parts:
        cur = cur / part
        if cur.is_symlink():
            return "its path contains a symbolic link"
    try:
        if cur.is_file() and cur.stat().st_nlink > 1:
            return "it is a hard link (more than one name for the same bytes)"
    except OSError:
        return "its location cannot be read"
    return None


def _evidence_problem(reader, rel):
    """CR8-14: evidence a registered record cites is a plain file inside the title (never under media/, never a hard link)
    or under the repository's compliance folder. Same rule as for the record itself."""
    return _located(reader, rel)


def _review_time(value):
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (ValueError, OverflowError):
        return None
    return dt if dt.tzinfo is not None else None


def _item_of(subject):
    item, platform = subject.get("decision"), subject.get("platform")
    if item in ("content_id", "content_id_not_applicable", "monetisation") and platform in ("youtube", "instagram"):
        return {"content_id": "content_id_", "content_id_not_applicable": "content_id_not_applicable_",
                "monetisation": "monetisation_"}[item] + platform
    return item


def _territory_problem(areas):
    """RC11-05, RC12-06: why a territory list is unusable, named; None when it names no fault. Never raises on a wrong type."""
    if not isinstance(areas, list):
        return f"list is not a list ({areas!r})"[:200]
    bad = [t if isinstance(t, str) else repr(t) for t in areas if not (isinstance(t, str) and REGION.fullmatch(t))]
    if bad:
        return (", ".join(bad) + " is not an assigned ISO 3166-1 alpha-2 code")[:200]
    twice = sorted({t for t in areas if areas.count(t) > 1})
    return (", ".join(twice) + " is listed twice") if twice else None


def note_asset_kinds(reader, rows):
    """Remember each asset row's kind by id and by sha256, so a review's needed scope can name the uses of the asset."""
    kinds = {}
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and isinstance(row.get("kind"), str):
            for key in (row.get("id"), row.get("sha256")):
                if isinstance(key, str):
                    kinds[key] = row["kind"]
    try:
        reader.asset_kinds = kinds
        reader.captures = capture_bindings(rows, getattr(reader, "now", None))
    except AttributeError:
        pass


def note_distribution(reader, destinations):
    """Remember where the film is distributed: "worldwide" when any destination may be worldwide (or when none is known), else
    the sorted union of the restricted destinations' territories. The six-region website whitelist is NOT this: a social
    publication is judged by its own destinations."""
    value = WORLDWIDE
    if isinstance(destinations, list) and destinations and all(
            isinstance(d, dict) and d.get("scope") == "RESTRICTED" and isinstance(d.get("territories"), list) for d in destinations):
        value = sorted({t for d in destinations for t in d["territories"] if isinstance(t, str)})
    try:
        reader.distribution_territories = value
    except AttributeError:
        pass


def needed_scope(reader, subject):
    """(territories, uses) a review of `subject` has to cover. Territories: the destinations' (worldwide unless every
    destination is restricted, and worldwide when they are not known). Uses: commercial always; monetised for a monetisation
    item; redistribution for an asset-rights item (platforms redistribute the film with it); synchronisation for music or
    sound; derivative for a book or translation (the adaptation route)."""
    item = _item_of(subject)
    territories = getattr(reader, "distribution_territories", None)
    territories = territories if territories == WORLDWIDE or (isinstance(territories, list) and territories) else WORLDWIDE
    uses = {"commercial"}
    if isinstance(item, str) and item.startswith("monetisation"):
        uses.add("monetised")
    if item in _ASSET_ITEMS:
        uses.add("redistribution")
    kinds = getattr(reader, "asset_kinds", None) or {}
    kind = kinds.get(subject.get("asset")) or kinds.get(subject.get("asset_sha256"))
    if kind in ("music", "sound"):
        uses.add("synchronisation")
    if kind in ("book", "translation"):
        uses.add("derivative")
    return territories, sorted(uses)


def scope_refusals(scope, need):
    """Why a record's `scope` is malformed or does not cover `need` ((territories, uses)); [] when it does. A wider scope
    passes; what is missing is named."""
    if not isinstance(scope, dict) or set(scope) != set(SCOPE_KEYS):
        return ["scope must be an object with exactly territories and uses"]
    out = []
    terr, uses = scope["territories"], scope["uses"]
    if terr == WORLDWIDE:
        pass
    elif not isinstance(terr, list) or not terr or not all(isinstance(t, str) and REGION.fullmatch(t) for t in terr) \
            or terr != sorted(set(terr)):
        out.append('scope.territories must be "worldwide" or a sorted list of distinct ISO 3166-1 alpha-2 codes')
        terr = None
    if not isinstance(uses, list) or not uses or not all(isinstance(u, str) and u in USES for u in uses) \
            or uses != sorted(set(uses)):
        out.append("scope.uses must be a sorted list of distinct uses from " + ", ".join(USES))
        uses = None
    need_terr, need_uses = need
    if terr is not None and terr != WORLDWIDE:
        missing = [WORLDWIDE] if need_terr == WORLDWIDE else sorted(set(need_terr) - set(terr))
        if missing:
            out.append("scope does not cover the territories the film is distributed to (missing " + ", ".join(missing) + ")")
    if uses is not None and set(need_uses) - set(uses):
        out.append("scope does not cover the uses this item needs (missing " + ", ".join(sorted(set(need_uses) - set(uses))) + ")")
    return out


MAX_QUOTES, MAX_QUOTE_CHARS, MIN_QUOTE_CHARS = 20, 400, 8
MIN_QUOTE_WORDS = 5                                       # RC12-03: a bare hedge ("subject to") can never be a quotation
# RC10-01, RC11-01: a quotation exempts hedge wording only when its file is a captured source of the title: a plain file under
# rights/licences/ or rights/pages/ whose path and sha256 are the licence_evidence {path, sha256} of an asset row in
# rights/assets.json that carries a source_url (http or https) and a fetch or read time (licence_evidence.fetched_at, or the
# row's licence_read_at). The folder alone is never enough, and no owner or repository file is a source (RC11-03).
SOURCE_DIRS = (("rights", "licences"), ("rights", "pages"))


def read_time(value):
    """The read or fetch time as an aware datetime (UTC when no zone is written); None when it is not a time."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (ValueError, OverflowError):
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def after_clock(value, now):
    """True when a read time is later than the decision clock (with the same small skew as a review date)."""
    at = read_time(value)
    return at is not None and at > (now or datetime.now(timezone.utc)) + REVIEW_SKEW


OWN_REPOSITORY = "reo-earnalism-maison"


def public_url(url):
    """RC12-05: an http(s) address on a dotted public host: no localhost, bare label, IP address or local-network suffix."""
    if not isinstance(url, str) or not re.match(r"^https?://\S+$", url.strip()):
        return False
    if OWN_REPOSITORY in unquote(unquote(url)).casefold():      # rules 14 (L3): this project cannot be its own source
        return False
    try:
        host = (urlsplit(url.strip()).hostname or "").rstrip(".")
    except ValueError:
        return False
    labels = host.split(".")
    return len(labels) >= 2 and all(labels) and bool(re.fullmatch(r"[a-z]{2,}|xn--[a-z0-9-]+", labels[-1])) \
        and labels[-1] not in ("localhost", "local", "internal", "lan", "home", "localdomain")


def capture_bindings(rows, now=None):
    """{sha256: {path, ...}}: the licence or page files an asset row binds to a source address and a fetch or read time."""
    out = {}
    for row in rows if isinstance(rows, list) else []:
        ev = row.get("licence_evidence") if isinstance(row, dict) else None
        if not isinstance(ev, dict) or not isinstance(ev.get("sha256"), str) or not isinstance(ev.get("path"), str):
            continue
        if not public_url(row.get("source_url")):
            continue
        times = [t for t in (ev.get("fetched_at"), row.get("licence_read_at")) if read_time(t) is not None]
        if times and not any(after_clock(t, now) for t in times):
            out.setdefault(ev["sha256"], set()).add(ev["path"])
    return out


def captured_source(reader, rel, sha):
    """True when the title file `rel` with this sha256 is a captured source (see above). Fails closed on every doubt: no `..`,
    no absolute, backslash or @repo path, no symbolic or hard link, and an exact path and hash binding in the ledger."""
    if not isinstance(rel, str) or not rel or rel.startswith("/") or rel.startswith("@") or "\\" in rel \
            or any(p in (".", "..", "") for p in rel.split("/")):
        return False
    parts = Path(rel).parts
    if not (len(parts) >= 3 and parts[:2] in SOURCE_DIRS and _located(reader, rel) is None):
        return False
    return isinstance(sha, str) and rel in (getattr(reader, "captures", None) or {}).get(sha, ())


_BLOCK_TAG = re.compile(r"</?(?:p|div|li|ul|ol|h[1-6]|br|tr|td|th|table|title|head|body|html|section|article)\b[^<>]*>",
                        re.IGNORECASE)
_PARAGRAPH = re.compile(r"(?:\r\n?|\n)[ \t]*(?:\r\n?|\n)")
_SOURCE_SENTENCE = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"')\u201d\u2019]))\s+(?=[\"'(\u201c\u2018]?[A-Z0-9])")


def whole_sentences(source, text):
    """RC14-07: the run of whole sentences of `source` that is `text` (closing punctuation aside), else None. A boundary is a
    paragraph or HTML block, or . ! ? followed by a capital or a digit; anything doubtful is not a boundary."""
    want = text.rstrip(" .!?;:,")
    for block in _PARAGRAPH.split(_BLOCK_TAG.sub("\n\n", source)):
        parts = [p for p in _SOURCE_SENTENCE.split(flat(block)) if p]
        for i in range(len(parts)):
            run = ""
            for part in parts[i:]:
                run = (run + " " + part).strip()
                if len(run) > len(text) + 8:
                    break
                if run.rstrip(" .!?;:,") == want:
                    return run
    return None


def verified_quotes(reader, doc):
    """({sha256: (whole sentences, ...)}, problems, {sha256: (every verbatim text, ...)}). A quotation is {sha256, text}: text taken verbatim from a file the record cites by that sha256.
    Only a quotation found verbatim (white space and format characters aside) in its cited, hash-matching file is returned; a
    quotation that is not is a problem. RC10-01: the file must be a captured source (captured_source), or the quotation is a
    problem and exempts nothing; two quotations that overlap in one file (or repeat) are a problem. It is exempt from the
    hedge list only; the negative words always apply."""
    raw = doc.get("quotations") if isinstance(doc, dict) else None
    if not isinstance(raw, list):
        return {}, ["quotations must be a list ([] when nothing is quoted)"], {}
    if len(raw) > MAX_QUOTES:
        return {}, [f"more than {MAX_QUOTES} quotations"], {}
    cited = {r.get("sha256"): r.get("path") for r in (doc.get("evidence") or []) if isinstance(r, dict)} \
        if isinstance(doc.get("evidence"), list) else {}
    quotes, problems, spans, loose = {}, [], {}, {}       # loose: what rules 13 exempted, fragments included
    for q in raw:
        if not isinstance(q, dict) or set(q) != {"sha256", "text"} or not isinstance(q["text"], str) \
                or not isinstance(q["sha256"], str):
            problems.append("a quotation must be {sha256, text}")
            continue
        text = flat(q["text"])
        path = cited.get(q["sha256"])
        if not MIN_QUOTE_CHARS <= len(text) <= MAX_QUOTE_CHARS:
            problems.append(f"a quotation must be {MIN_QUOTE_CHARS} to {MAX_QUOTE_CHARS} characters")
        elif len([w for w in text.split() if any(c.isalpha() for c in w)]) < MIN_QUOTE_WORDS:
            problems.append(f"a quotation must be at least {MIN_QUOTE_WORDS} words")
        elif path is None or not reader.note(path) or reader.seen.get(path) != q["sha256"]:
            problems.append("a quotation's sha256 is not that of a file this record cites")
        elif not captured_source(reader, path, q["sha256"]):
            problems.append("a quotation from a file that is not a captured source (a rights/licences/ or rights/pages/ file that an "
                            "asset row binds, by path and sha256, to a source_url and a fetched_at) exempts nothing; reword the "
                            "hedge or resolve it")
        else:
            source = _plain_text(reader, path)
            at = flat(source).find(text) if source is not None else -1
            if at < 0:
                problems.append("a quotation is not found verbatim in the file its sha256 names")
            elif any(at < b and a < at + len(text) for a, b in spans.get(q["sha256"], ())):
                problems.append("quotations from one file overlap or repeat")
            else:
                spans.setdefault(q["sha256"], []).append((at, at + len(text)))
                loose[q["sha256"]] = loose.get(q["sha256"], ()) + (text,)
                sentences = whole_sentences(source, text)
                if sentences is None:                  # RC14-07: a fragment is judged as the reviewer's own words
                    continue
                quotes[q["sha256"]] = quotes.get(q["sha256"], ()) + (text,)
                exempted = getattr(reader, "exempted", None)
                if isinstance(exempted, set):          # rules 14 (L1): every exempted quotation is emitted, as sentences
                    item = doc.get("item")
                    exempted.add((str(item), q["sha256"], sentences))
    return quotes, problems, loose


def _all_quotes(quotes):
    return tuple(t for texts in quotes.values() for t in texts)


def _subject_sha(subject, kind):
    return subject.get({"script": "script_sha256", "asset": "asset_sha256", "master": "master_sha256",
                        "scope": "scope_sha256", "narration": "narration_sha256"}[kind])


def review_refusals(reader, doc, subject, _seen=None):
    """Why an eav.release-review/1 record does not say PASS for `subject`; [] when it does (see the block comment above)."""
    out = []
    item = _item_of(subject)
    kind = ITEM_KIND.get(item)
    if kind is None and subject.get("labelled") and isinstance(item, str) and item.startswith(LABEL_PREFIX) \
            and subject.get("item_kind") in LABEL_KINDS:
        kind = subject["item_kind"]                        # CR8-01: the item is the decision's own label, nothing general
    not_applicable = str(item).startswith("content_id_not_applicable_")      # no upload exists on a platform that is not used
    want = set(_REVIEW_KEYS) | (({"master_sha256"} if not_applicable else {"master_sha256", "upload_identity"})
                                if str(item).startswith("content_id_") else set())
    if set(doc) - want:
        out.append("has an unknown key: " + ", ".join(sorted(map(str, set(doc) - want))))
    if want - set(doc):
        out.append("lacks " + ", ".join(sorted(want - set(doc))))
    if out:
        return out
    if kind is None:
        return [f"has no registered item for {subject.get('decision')!r}"]
    if not isinstance(doc["conditions"], list):
        out.append("conditions must be a list ([] for a PASS)")
    elif doc["conditions"]:
        out.append("has conditions, which a PASS cannot carry: "
                   + "; ".join(str(c)[:80] for c in doc["conditions"][:8]) + " (resolve each, or the verdict is not PASS)")
    out += scope_refusals(doc["scope"], needed_scope(reader, subject))
    quotes, quote_problems, loose = verified_quotes(reader, doc)
    out += quote_problems
    title = getattr(reader, "title_id", None)
    if not _text(title):
        out.append("cannot be bound to a title: the title declares no id (rights/assets.json must carry a top-level title)")
    elif doc["title_id"] != title:
        out.append("is for another title")
    subj = doc["subject"]
    sha = _subject_sha(subject, kind)
    if not isinstance(subj, dict) or set(subj) != {"kind", "sha256"} or subj["kind"] != kind:
        out.append(f"has no subject of kind {kind}")
    elif not isinstance(subj["sha256"], str) or not SHA.fullmatch(subj["sha256"]) or not _text(sha) or subj["sha256"] != sha:
        out.append(f"is about another {kind} (subject sha256 differs)")
    if doc["item"] != item:
        out.append(f"is for item {doc['item']!r}, not {item!r}")
    if doc["verdict"] != "PASS":
        out.append(f"verdict is {doc['verdict']!r}")
    people = [doc["reviewer"], doc["producer"]]
    if not all(isinstance(x, str) and _ROLE.match(x) for x in people):
        out.append("reviewer and producer must be role identifiers (letters, digits, . _ : -), not names")
    elif doc["reviewer"].strip().casefold() == doc["producer"].strip().casefold():
        out.append("reviewer and producer are the same")
    by = subject.get("by")
    if "by" in subject and (not _text(by) or doc["reviewer"] != by):          # CR8-04: the record's reviewer IS the decision's by
        out.append(f"reviewer {doc['reviewer']!r} is not the decision's own reviewer {by!r}")
    declared = getattr(reader, "producer", None)
    if not _text(declared):
        out.append("cannot be bound to a producer: the title declares none (rights/assets.json must carry a top-level producer)")
    elif doc["producer"] != declared:
        out.append(f"names producer {doc['producer']!r}, not the producer the title declares")
    at = _review_time(doc["reviewed_at"])
    now = getattr(reader, "now", None) or datetime.now(timezone.utc)
    if at is None or at < MIN_REVIEW_DATE or at > now + REVIEW_SKEW:
        out.append("reviewed_at is missing, has no zone, is before 2026-01-01 or is later than the decision clock")
    if not _text(doc["basis"]):
        out.append("has no basis")
    elif _basis_hedged(doc["basis"], _all_quotes(quotes), _all_quotes(loose)):
        out.append("its basis qualifies the verdict (awaiting, not yet, subject to, provisional, pending, ...); a hedging "
                   "word that is a verbatim quotation must stand inside quotation marks and be listed in quotations with its "
                   "source file's sha256, or be reworded")
    if item.startswith("content_id_"):
        if doc["master_sha256"] != subject.get("master_sha256"):
            out.append("names another master_sha256")
        if not not_applicable and (not _text(doc["upload_identity"]) or doc["upload_identity"] != subject.get("upload_identity")):
            out.append("names another upload_identity")
    seen = set(_seen or ())
    evidence = doc["evidence"]
    if not isinstance(evidence, list) or not evidence:
        out.append("cites no evidence")
        return out
    for ref in evidence:
        if not isinstance(ref, dict) or set(ref) != {"path", "sha256"} or not isinstance(ref["sha256"], str) \
                or not SHA.fullmatch(ref["sha256"]) or not isinstance(ref["path"], str):
            out.append(f"cites evidence {ref!r} that is not a {{path, sha256}} reference")
            continue
        if ref["path"] in seen:
            out.append("cites evidence in a loop: " + ref["path"])
            continue
        if not reader.note(ref["path"]) or reader.seen.get(ref["path"]) != ref["sha256"]:
            out.append(f"cites evidence {ref['path']} that is missing or does not match its hash")
            continue
        where = _evidence_problem(reader, ref["path"])
        if where:
            out.append(f"cites evidence {ref['path']} but {where}")
            continue
        _cite(reader, ref["path"])
        rel, _sha, nested, errors, like = _read_cited(reader, ref)
        own, own13 = quotes.get(ref["sha256"], ()), loose.get(ref["sha256"], ())          # RC12-03: a quotation is exempt only in the source file it was taken from
        out += errors
        if errors:
            continue
        if not like:                                          # CR8-03: prose the record vouches for is read and scanned too
            text = _plain_text(reader, rel)
            if text is not None and _hedged(text, own, own13):        # CR9-01: a hedge in cited prose is as bad as a negative word
                out.append(f"evidence {rel} says something a PASS cannot rest on (a negative or hedging word in its text)")
            continue
        for d in nested if isinstance(nested, list) else [nested]:
            if isinstance(d, dict) and d.get("schema") in KNOWN_EVIDENCE:       # R4: a registered entry must say PASS too
                if rel.lower().endswith(".jsonl"):
                    out.append(f"evidence {rel} is a .jsonl file, which is never a registered record")
                else:
                    out += [f"evidence {rel} {w}" for w in _registered_refusals(reader, rel, d, subject, seen | {ref["path"]})]
            else:                                              # CR8-03: every other cited file is scanned as well
                out += [f"evidence {rel}: {w}: {why}" for w, why in tripwire(d, hedge=True, quotes=own, quotes13=own13) + status_refusals(d)]
    return out


def _plain_text(reader, rel):
    """The text of a small cited file that is not JSON; None when it cannot be decoded (binary evidence is hash-only)."""
    try:
        p = reader.path(rel)
        if p is None or p.stat().st_size > MAX_EVIDENCE_BYTES:
            return None
        return p.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None


def _registered_refusals(reader, rel, doc, subject, seen=None):
    """Everything that stops a registered record at `rel` supporting `subject`: location, title, the schema's own checks,
    and the tripwire. [] when it supports it."""
    out = []
    why = _located(reader, rel)
    if why:
        out.append(why)
    if isinstance(rel, str) and rel.lower().endswith(".jsonl"):
        out.append("a .jsonl file is never a registered record")
    if doc.get("schema") == REVIEW_SCHEMA:
        out += review_refusals(reader, doc, subject, seen)
    else:
        title = getattr(reader, "title_id", None)
        if not _text(title):
            out.append("cannot be bound to a title: the title declares no id (rights/assets.json must carry a top-level title)")
        elif doc.get("title_id") != title:
            out.append("carries no top-level title_id equal to the id this title declares")
        out += _record_refusals(doc, subject)
    found = verified_quotes(reader, doc) if doc.get("schema") == REVIEW_SCHEMA else ({}, [], {})
    out += [f"{where}: {why}" for where, why in
            tripwire(doc, hedge=True, quotes=_all_quotes(found[0]), quotes13=_all_quotes(found[2]))]
    return out


def _record_refusals(doc, subject):
    """Why a legacy registered record cannot support a PASS for `subject`; [] when it says exactly PASS for it."""
    schema, decision = doc.get("schema"), subject.get("decision")
    if schema == MUSIC_EVIDENCE:
        asset = subject.get("asset")
        if decision in _STEM_DECISIONS + ("exclusive_claims", "content_id", "content_id_not_applicable", "monetisation") \
                and _text(asset):
            stems = doc.get("per_stem")
            stem = next((s for s in stems if isinstance(s, dict) and s.get("id") == asset), None) if isinstance(stems, list) else None
            if stem is None:
                return [f"has no entry for asset {asset}"]
            if not _text(subject.get("asset_sha256")) or stem.get("asset_sha256") != subject["asset_sha256"]:
                return [f"its entry for {asset} names different asset bytes"]
            value = stem.get(decision) if decision in _STEM_DECISIONS + ("exclusive_claims", "monetisation") else stem.get("content_id")
            if decision in _STEM_DECISIONS:
                return [] if _says_pass(value) else [f"says {value!r} for {decision} of {asset}"]
            if decision == "exclusive_claims":
                ok = isinstance(value, dict) and value.get("result") == "not_claimed"
                return [] if ok else [f"says {value!r} for exclusive_claims of {asset}"]
            if decision in ("content_id", "content_id_not_applicable"):
                key = "platform_checks" if decision == "content_id" else "not_applicable"
                per_platform = value.get(key) if isinstance(value, dict) else None
                platform = subject.get("platform")
                ok = isinstance(value, dict) and value.get("checked") is True and isinstance(per_platform, dict) \
                    and _says_pass(per_platform.get(platform))
                if not ok:
                    return [f"records no PASS in content_id.{key} for {platform} of {asset} ({value!r})"]
                out = []
                if not _text(subject.get("master_sha256")) or value.get("master_sha256") != subject["master_sha256"]:
                    out.append(f"content_id of {asset} is not bound to this master (master_sha256)")
                ids = value.get("upload_identity")
                if decision == "content_id" and (not isinstance(ids, dict) or not _text(subject.get("upload_identity"))
                                                 or ids.get(platform) != subject["upload_identity"]):
                    out.append(f"content_id of {asset} names another upload identity for {platform}")
                return out
            platforms = subject.get("platforms") or ("youtube", "instagram")
            ok = isinstance(value, dict) and all(isinstance(value.get(p), str) and value[p].strip() == "eligible_assessed"
                                                  for p in platforms)
            return [] if ok else [f"does not assess monetisation as eligible_assessed for {asset} ({value!r})"]
        return [f"has no status for {decision or 'this decision'}" + (f" of {asset}" if asset else "")]
    if schema == SCRIPT_EVIDENCE:
        if decision != "originality":
            return [f"has no status for {decision or 'this decision'}"]
        out = []
        if not _says_pass(doc.get("whole_originality_or_legal_clearance")):
            out.append(f"whole_originality_or_legal_clearance is {doc.get('whole_originality_or_legal_clearance')!r}")
        want = subject.get("script_sha256")
        if not _text(want) or doc.get("script_sha256") != want:      # a top-level binding, absent is a refusal
            out.append("carries no top-level script_sha256 equal to the cleared script's hash")
        nested = {v.get("script_sha256") for v in doc.values() if isinstance(v, dict) and "script_sha256" in v}
        if _text(want) and nested - {want}:
            out.append("names a different script hash in a nested block")
        return out
    if schema == REGION_EVIDENCE:
        if decision not in ("legal_release", "regions", "scope"):
            return [f"has no status for {decision or 'this decision'}"]
        out = []
        script, master = subject.get("script_sha256"), subject.get("master_sha256")
        if not ((_text(script) and doc.get("script_sha256") == script) or (_text(master) and doc.get("master_sha256") == master)):
            out.append("carries no top-level script_sha256 or master_sha256 equal to this decision's script or master")
        rows = doc.get("records")
        rows = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
        have = {r.get("region") for r in rows}
        need = subject.get("regions") or []
        if not need or not set(need) <= have:
            out.append("does not cover every active region" if need else "cannot be matched to the active regions")
        for r in rows:
            if r.get("region") in need and not _says_pass(r.get("title_clearance")):
                out.append(f"{r.get('region')}: title_clearance is {r.get('title_clearance')!r}")
            if decision == "scope" and r.get("region") in need and not _says_pass(r.get("worldwide_social_distribution_clearance")):
                out.append(f"{r.get('region')}: worldwide_social_distribution_clearance is "
                           f"{r.get('worldwide_social_distribution_clearance')!r}")
        return out
    return []


def _cite(reader, rel, artifact=False):
    """RC14-02: note that `rel` is cited as evidence; releasegate asks the reader to open one that is not text."""
    cite = getattr(reader, "cite", None)
    if cite is not None:
        cite(rel, artifact)


def evidence_refusals(reader, refs, subject):
    """(refusals, unchecked) for the evidence a PASS cites. Every PASS needs support: at least one hash-bound, correctly
    located registered record that says PASS for this item, subject and title. A registered record that is cited and does
    not support the item is itself a refusal. `unchecked` lists what no registered schema read (context only, counted for
    nothing); it is also added to `reader.unchecked` so the decision document lists it, PASS or not. Never raises."""
    subject = dict(subject or {})
    subject.setdefault("master_sha256", getattr(reader, "film_sha", None))
    item = _item_of(subject)
    refusals, unchecked, supported = [], [], 0
    trace = getattr(reader, "unchecked", None)
    if trace is None:
        try:
            trace = reader.unchecked = set()
        except AttributeError:
            trace = set()
    relied = getattr(reader, "relied", None)
    if relied is None:
        try:
            relied = reader.relied = {}
        except AttributeError:
            relied = {}
    labelled = subject.get("labelled") is True and isinstance(item, str) and item.startswith(LABEL_PREFIX) \
        and subject.get("item_kind") in LABEL_KINDS
    if item not in ITEM_KIND and not labelled:
        refusals.append(f"no registered review item exists for {subject.get('decision')!r}")
    for ref in refs if isinstance(refs, list) else []:
        try:
            rel, sha, parsed, errors, like = _read_cited(reader, ref)
        except Exception as exc:                       # noqa: BLE001 - a bad input is a refusal, never a crash
            refusals.append(f"evidence {ref!r} cannot be read ({type(exc).__name__})")
            continue
        refusals += errors
        if errors:
            continue
        _cite(reader, rel)
        hashed = isinstance(ref, dict) and isinstance(ref.get("sha256"), str) and ref["sha256"] == sha and rel is not None
        docs = parsed if isinstance(parsed, list) and rel and rel.lower().endswith(".jsonl") else [parsed]
        record = docs[0] if len(docs) == 1 and isinstance(docs[0], dict) and docs[0].get("schema") in KNOWN_EVIDENCE else None
        if record is None:
            if rel is not None and sha is not None:
                unchecked.append(rel)
                trace.add(rel)
            continue
        if not hashed:                                  # a registered record cited without its hash supports nothing
            refusals.append(f"evidence {rel} is a registered record cited without its sha256")
            continue
        why = _registered_refusals(reader, rel, record, subject)
        refusals += [f"evidence {rel} ({record['schema']}) {w}" for w in why]
        if record["schema"] != REVIEW_SCHEMA:         # CR8-02: a legacy record names no reviewer; it supports only as nested evidence
            if not why:                               # context only: listed, counted for nothing
                unchecked.append(rel)
                trace.add(rel)
            continue
        if not why:
            supported += 1
            relied[(rel, item)] = {"path": rel, "sha256": sha, "schema": record["schema"], "item": item,
                                   "reviewer": record.get("reviewer"), "producer": record.get("producer")}
            cites = getattr(reader, "relied_cites", None)
            if isinstance(cites, dict):
                cites[(rel, item)] = sorted({r["path"] for r in record.get("evidence", []) if isinstance(r, dict)
                                             and isinstance(r.get("path"), str)}) if isinstance(record.get("evidence"), list) else []
    if not supported:
        refusals.append("no registered, hash-bound review record that says PASS for this item, subject and title is cited "
                        "(prose, notes and unregistered files count for nothing)")
    return refusals, unchecked


class _Check:
    def __init__(self, reader, film_sha, active, now):
        self.reader, self.film_sha, self.active, self.now = reader, film_sha, active, now
        try:
            reader.now = now                  # the decision's clock, for reviewed_at
            reader.distribution_territories = None      # rules 10: worldwide until the destinations are read (the strict side)
        except AttributeError:
            pass
        self.ai_present = False
        self.deadlines = []
        self.human_only = False
        self.panel_barred, self.film_duration = False, None
        self.required_sources = set()
        self.required_ai_sources = set()
        self.required_ai_voice_sources = set()
        self.cleared_script_sha = None
        self.default_kind = "master"                  # what a decision with no item of its own is about (its label is its item)
        self.monetisation_requested = set()
        self.narration_master_ref = None
        self.narration_master_sha = None
        self.gates = {g: {"status": "PASS", "open": [], "evidence": []} for g in GATES}
        self.publication = {"artifacts": {}, "package_sha256": None, "metadata_sha256": None, "metadata_record_sha256": None, "distribution": [], "targets": [], "platforms": [], "platform": None, "channel_id": None}

    def add(self, gid, reason, status="HOLD"):
        g = self.gates[gid]
        if RANK[status] > RANK[g["status"]]:
            g["status"] = status
        if reason not in g["open"]:
            g["open"].append(reason)

    def evidence(self, gid, path):
        if path not in self.gates[gid]["evidence"]:
            self.gates[gid]["evidence"].append(path)

    def date(self, gid, value, label):
        dt = _time(value)
        if dt is None or dt > self.now:
            self.add(gid, label + ": missing, future or non-UTC date")
            return None
        return dt

    def ref(self, gid, ref, label):
        if not isinstance(ref, dict) or not _text(ref.get("path")) or not isinstance(ref.get("sha256"), str) or not SHA.fullmatch(ref["sha256"]):
            self.add(gid, label + ": no hash-bound file reference")
            return None
        path = ref["path"]
        try:
            ok = self.reader.note(path) and self.reader.seen.get(path) == ref["sha256"]
        except Exception:
            ok = False
        if not ok:
            self.add(gid, label + ": file missing/unreadable or hash changed")
            return None
        self.evidence(gid, path)
        _cite(self.reader, path, artifact=True)
        return ref["sha256"]

    def doc(self, gid, ref, schema, label, exact_path=None):
        if exact_path and (not isinstance(ref, dict) or ref.get("path") != exact_path):
            self.add(gid, label + ": must reference " + exact_path)
            return {}
        if not self.ref(gid, ref, label):
            return {}
        try:
            doc, _ = self.reader.json(ref["path"], schema)
        except Exception:
            doc = None
        if not isinstance(doc, dict) or doc.get("schema") != schema or self.reader.seen.get(ref["path"]) != ref["sha256"]:
            self.add(gid, label + ": malformed/schema mismatch")
            return {}
        return doc

    def decision(self, gid, obj, label, na=False, current_expiry=True, subject=None, panel=False):
        if not isinstance(obj, dict):
            self.add(gid, label + ": no typed decision")
            return False
        st = obj.get("status")
        if "kind" in obj and obj["kind"] not in DECISION_KINDS and not (panel and obj["kind"] == PANEL_KIND):
            self.add(gid, label + ": kind is not one of " + ", ".join(DECISION_KINDS))
        if st == "FAIL":
            self.add(gid, label + ": recorded violation/failure", "FAIL")
        elif st not in ("PASS", "N/A"):
            self.add(gid, label + ": missing, unknown or held status")
        good = st == "PASS" or (na and st == "N/A")
        if st == "N/A" and (not na or not _text(obj.get("reason"))):
            self.add(gid, label + ": N/A requires applicability, reason and evidence")
            good = False
        if not _text(obj.get("by")) or not self.date(gid, obj.get("at"), label):
            self.add(gid, label + ": reviewer/date incomplete")
            good = False
        ev = obj.get("evidence")
        if not isinstance(ev, list) or not ev:
            self.add(gid, label + ": no evidence")
            good = False
        else:
            for i, ref in enumerate(ev):
                if not self.ref(gid, ref, f"{label} evidence {i}"):
                    good = False
        if obj.get("open") != []:
            self.add(gid, label + ": unresolved items or malformed open list")
            good = False
        if st == "PASS":
            # rules 7: every PASS needs a registered, hash-bound review record that says PASS for this item and subject
            if subject is None:                       # CR8-01: the decision's own label is its item
                subject = {"decision": label_item(label), "labelled": True, "item_kind": self.default_kind}
            subject = dict(subject, regions=self.active, master_sha256=self.film_sha)
            subject.setdefault("by", obj.get("by"))   # CR8-04: the record's reviewer is this decision's reviewer
            if self.cleared_script_sha:
                subject.setdefault("script_sha256", self.cleared_script_sha)
            refusals, unchecked = evidence_refusals(self.reader, ev if isinstance(ev, list) else [], subject)
            for why in refusals:
                self.add(gid, f"{label}: PASS refused, {why}")
                good = False
            if unchecked and not good:
                self.add(gid, f"{label}: evidence content not machine-checked: {', '.join(unchecked)}")
        if current_expiry and "valid_until" in obj:
            self.deadline(gid, obj.get("valid_until"), label)
        return good

    def deadline(self, gid, value, label):
        until = _time(value)
        if until is None or until <= self.now:
            self.add(gid, label + ": missing/expired UTC validity deadline")
        if until is not None:
            self.deadlines.append(until)
        return until

    def bytes(self, gid, ref, label):
        if not self.ref(gid, ref, label):
            return None
        try:
            raw = self.reader.path(ref["path"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
                raise ValueError("file changed")
            return raw
        except Exception:
            self.add(gid, label + ": unreadable or changed bytes")
            return None

    def scope(self, obj, distribution, label):
        gid = "regions.eligibility"
        if not isinstance(obj, dict):
            self.add(gid, label + ": rights distribution scope is unknown")
            return
        reviewed = self.decision(gid, obj.get("review"), label + " scope", subject={"decision": "scope", "asset": label,
                                                                                    "scope_sha256": _hash({k: v for k, v in obj.items() if k != "review"})})
        scope = obj.get("scope")
        if obj.get("basis") not in ("assessment_coverage", "licence_limit"):
            self.add(gid, label + ": scope evidence basis unknown")
        areas = obj.get("territories")
        platforms = obj.get("platforms")
        if not isinstance(platforms, list) or not platforms or any(p not in ("youtube", "instagram") for p in platforms):
            self.add(gid, label + ": licensed/cleared publication platforms unknown")
        elif any(d["platform"] not in platforms for d in distribution):
            self.add(gid, label + ": rights do not cover a destination platform", "FAIL" if reviewed and obj.get("basis") == "licence_limit" else "HOLD")
        if scope == "WORLDWIDE" and areas == []:
            return
        if scope != "LIMITED" or not self.regions(areas):
            why = _territory_problem(areas) if scope == "LIMITED" else None
            if why:
                self.add(gid, label + ": rights territory " + why)
            self.add(gid, label + ": worldwide rights not established")
            return
        for d in distribution:
            if d["scope"] == "WORLDWIDE" or not set(d["territories"]).issubset(areas):
                self.add(gid, label + ": rights do not cover the actual publication scope", "FAIL" if reviewed and obj.get("basis") == "licence_limit" else "HOLD")

    @staticmethod
    def regions(value):
        return isinstance(value, list) and bool(value) and all(isinstance(x, str) and REGION.fullmatch(x) for x in value) and len(value) == len(set(value))

    def bind(self, gid, rel):
        """Put a file the panel rests on among the verdict's hash-bound files; its path, else a refusal."""
        rel = posixpath.normpath(rel)
        # The spend ledgers are live logs: bound by file hash in the verdict, but no gate's wording (releasegate refuses
        # to rely on a whole live log), so they are noted for no gate.
        quiet = getattr(self.reader, "for_gates", None) if rel in (PANEL_LEDGER, PANEL_IDENTITIES) else None
        with quiet() if quiet else nullcontext():
            found = self.reader.note(rel)
        if not found:
            raise ValueError("missing file: " + rel[-80:])
        self.evidence(gid, rel)
        return self.reader.path(rel)

    def packet_questions(self, gid, result_rel, result):
        """(packet.json path, {id: ask}) of exactly the packet the result names."""
        from . import gemini_review as gr
        rel = posixpath.join(posixpath.dirname(result_rel), result["packet"]["path"])
        doc = _strict_json(self.bind(gid, rel).read_text(encoding="utf-8"))
        if hashlib.sha256(gr.canonical(doc)).hexdigest() != result["packet"]["sha256"]:
            raise ValueError("the packet is not the one reviewed")
        return posixpath.normpath(rel), {q["id"]: q["ask"] for q in doc["checklist"]}

    def model_check(self, entry, label, gid, rubric):
        """(modality, (from_s, to_s) of the film, ledger key, file shas) of a gemini-review result that holds, else None."""
        from . import gemini_review as gr

        def no(why):
            self.add(gid, label + ": " + why)

        if not isinstance(entry, dict):
            no("not a {result, build} record")
            return None
        raw = self.bytes(gid, entry.get("result"), label + " result")
        if raw is None:
            return None
        try:
            ledger, policy_path = self.bind(gid, PANEL_LEDGER), self.bind(gid, PANEL_POLICY)
            res = _strict_json(raw.decode("utf-8"))
            if res.get("schema") != gr.SCHEMA or res.get("status") != "ok" or res.get("provider") != "gemini":
                no("not a gemini-review result with status ok")
                return None
            rel = posixpath.normpath(entry["result"]["path"])
            # self-hash, stored response, re-derived request, packet and media on disk, ledger reservation and settle
            problems = gr.check(self.reader.path(rel), ledger=ledger, policy_path=policy_path)
            if problems:
                no("result does not hold: " + "; ".join(problems[:3])[:400])
                return None
            # the hash recorded beside the provider ledger when the run finished: a re-hashed edit does not match it
            self.bind(gid, PANEL_IDENTITIES)
            done = [r for r in gr._identity_rows(ledger)[1] if r["row"] == "done"
                    and r.get("identity") == res["identity"] and r.get("review_id") == res["review_id"]]
            if (not done or any(r.get("result_sha256") != res["result_sha256"] for r in done)
                    or not any(res["final_key"] in (r.get("sent") or []) for r in done)):
                no("the result hash differs from the one the provider ledger recorded, or none was recorded")
                return None
            sha, mode = res["candidate"]["sha256"], gr.MODALITY.get(res["candidate"]["role"])
            if mode not in ("video", "audio"):
                no("not a video or audio review")
                return None
            policy, error = self.reader.json(PANEL_POLICY, "eav.provider-spend-policy/1")
            rv = (((policy or {}).get("providers") or {}).get("gemini") or {}).get("review") or {}
            model = (rv.get("models") or {}).get(res.get("model")) or {}
            control = (model.get("capability") or {}).get(mode) or {}
            if (error or (rv.get("capability_gate") or {}).get("enforced") is not True
                    or model.get("ledger_model_version") != res.get("model_version") or control.get("status") != "validated"
                    or not control.get("relied_on_for") or not _text(control.get("record"))):
                no("the canonical policy does not record this model as validated for " + mode)
                return None
            record = self.bytes(gid, {"path": "@repo/" + control["record"], "sha256": control.get("record_sha256")},
                                label + " canonical " + mode + " controls")
            if record is None or res["model"].encode() not in record:
                no("canonical control evidence does not bind the reviewed model")
                return None
            packet_rel, questions = self.packet_questions(gid, rel, res)
            pk = gr.load_packet(self.reader.path(packet_rel), gr.review_policy(gr.ps.load_policy(policy_path)))
            self.bind(gid, posixpath.join(posixpath.dirname(rel), "response.json"))
            for name in [pk["candidate"]["path"]] + [x["path"] for x in pk["sources"].values() if x.get("path")]:
                self.bind(gid, posixpath.join(posixpath.dirname(packet_rel), name))
            refused = _ai_answer_refusals(rubric, mode, questions, res)
            if not set(control["relied_on_for"]) <= set(questions):
                refused.append("a validated check of this modality was not asked")
            if res.get("injection_suspected") is not False:
                refused.append("injection suspected")
            if refused:
                no("; ".join(refused[:4]))
                return None
            seconds = pk["candidate"]["seconds"]
            if sha == self.film_sha:
                return mode, (0.0, seconds), res["final_key"]
            raw = self.bytes(gid, entry.get("build"), label + " build record")
            build = _strict_json(raw.decode("utf-8")) if raw is not None else {}
            row = [x for x in build.get("packets") or [] if isinstance(x, dict) and x.get("review_id") == res["review_id"]
                   and x.get("sha256") == sha]
            if (not str(build.get("schema")).endswith(".gemini-review-build/1")
                    or build.get("master_sha256") != self.film_sha or len(row) != 1):
                no("the reviewed file cannot be bound to this film")
                return None
            total, span = build.get("master_duration_s"), row[0].get("span_s")
            if (not _number(total) or not _number(self.film_duration) or abs(total - self.film_duration) > PANEL_SLACK_S
                    or not isinstance(span, list) or len(span) != 2 or not all(type(x) in (int, float) for x in span)
                    or not 0 <= span[0] < span[1] <= self.film_duration + PANEL_SLACK_S
                    or seconds < span[1] - span[0] - PANEL_SLACK_S):
                no("the build record does not give a span of this film's duration that the reviewed file is long enough for")
                return None
            return mode, (span[0], span[1]), res["final_key"]
        except Exception as exc:                       # noqa: BLE001 - an unexpected shape is a refusal
            no("unreadable model check (" + type(exc).__name__ + ")")
            return None

    def unlisted_reviews(self, listed, rubric, label, gid):
        """Every other finished review of this film (or of a file a build record ties to it) must be favourable too."""
        from . import gemini_review as gr
        try:
            ledger = self.reader.path(PANEL_LEDGER)
            tied = {self.film_sha}
            for found in sorted(Path(self.reader.path("rights/publication-contract.json")).parents[1].rglob("build-meta.json")):
                build = json.loads(found.read_text(encoding="utf-8"))
                if (isinstance(build, dict) and str(build.get("schema")).endswith(".gemini-review-build/1")
                        and build.get("master_sha256") == self.film_sha):
                    tied |= {x.get("sha256") for x in build.get("packets") or [] if isinstance(x, dict)}
            rows = gr._identity_rows(ledger)[1]
            for key, state in sorted(gr.ledger_states(ledger).items()):
                reserve = state["reserve"]
                if key in listed or reserve.get("candidate_sha256") not in tied or gr._outcome(state) != "ok":
                    continue
                try:
                    done = [r for r in rows if r["row"] == "done" and key in (r.get("sent") or [])][-1]
                    rel = posixpath.join(posixpath.dirname(PANEL_LEDGER), done["result"])
                    res = _strict_json(self.bind(gid, rel).read_text(encoding="utf-8"))
                    if not gr.result_hash_ok(res) or res["result_sha256"] != done["result_sha256"]:
                        raise ValueError("changed")
                    mode = gr.MODALITY[res["candidate"]["role"]]
                    refused = _ai_answer_refusals(rubric, mode, self.packet_questions(gid, posixpath.normpath(rel), res)[1], res)
                except Exception:                      # noqa: BLE001
                    refused = ["its verdict cannot be read"]
                if refused:
                    self.add(gid, f"{label}: an unlisted review of this film ({key}) is not favourable: {refused[0]}")
                    return False
            return True
        except Exception as exc:                       # noqa: BLE001
            self.add(gid, f"{label}: the ledger's other reviews of this film cannot be read ({type(exc).__name__})")
            return False

    def measurements(self, gid, obj, label):
        """A passing eav.master-measurements/1 of this film, resting on hash-bound measuring reports."""
        raw = self.bytes(gid, obj, label + " measurements")
        try:
            doc = _strict_json(raw.decode("utf-8"))
            checks, sources = doc["checks"], doc["sources"]
            if (set(doc) != {"schema", "film_sha256", "result", "checks", "sources"} or doc["schema"] != PANEL_MEASURES
                    or doc["film_sha256"] != self.film_sha or doc["result"] != "PASS" or not checks or not sources
                    or not all(isinstance(c, dict) and _text(c.get("id")) and c.get("result") == "PASS" for c in checks)
                    or status_refusals(doc)):
                return False
            for ref in sources:
                body = self.bytes(gid, ref, label + " measuring report")
                if body is None:
                    return False
                if ref["path"].lower().endswith(".json"):
                    report = _strict_json(body.decode("utf-8"))
                    if status_refusals(report) or any(report.get(k, True) is not True for k in ("all_pass", "pass", "ok")):
                        return False
            return True
        except Exception:                              # noqa: BLE001
            return False

    def review_panel(self, obj, label, gid):
        """An AI review panel: validated model checks on this film, measurements of it, what nobody judged, owner direction."""
        good = True

        def no(why):
            nonlocal good
            good = False
            self.add(gid, label + ": " + why)

        try:
            amendments = " ".join(self.reader.path(PANEL_AMENDMENTS).read_text(encoding="utf-8").split())
        except Exception:                              # noqa: BLE001
            amendments = ""
        if obj.get("owner_direction") != PANEL_DIRECTION or PANEL_SENTENCE not in amendments:
            no("owner direction CC+CT is not named, or the CC sentence is not in the amendments record")
        skipped = obj.get("not_judged")
        if not isinstance(skipped, list) or not skipped or not all(_text(x) for x in skipped):
            no("not_judged must list what no reviewer judged")
        if not self.measurements(gid, obj.get("measurements"), label):
            no("measurements are not a passing " + PANEL_MEASURES + " record of this film")
        try:
            rubric = _strict_json(self.bind(gid, PANEL_RUBRIC).read_text(encoding="utf-8"))
            if rubric.get("schema") != PANEL_RUBRIC_SCHEMA:
                raise ValueError("schema")
        except Exception:                              # noqa: BLE001
            no("the committed review rubric is missing or unreadable")
            return False
        checks, spans, listed = obj.get("model_checks"), {"video": [], "audio": []}, set()
        for i, entry in enumerate(checks if isinstance(checks, list) else []):
            got = self.model_check(entry, f"{label} model check {i}", gid, rubric)
            if got:
                spans[got[0]].append(got[1])
                listed.add(got[2])
            else:
                good = False
        if not spans["video"] or not spans["audio"]:
            no("needs at least one video and one audio model check that hold for this film")
        elif not _number(self.film_duration) or not all(_covers(x, self.film_duration) for x in spans.values()):
            no("the reviewed spans do not cover the whole film in both picture and sound")
        return self.unlisted_reviews(listed, rubric, label, gid) and good

    def independent(self, obj, producer, label, na=False, *, gid="prove.verdict", subject=None, panel=False):
        good = self.decision(gid, obj, label, na=na, subject=subject, panel=panel)
        if not _text(producer) or not isinstance(obj, dict) or not _text(obj.get("by")) or obj.get("by", "").strip().casefold() == str(producer).strip().casefold():
            self.add(gid, label + ": independent reviewer distinct from producer required")
            return False
        if obj.get("kind") == "person":
            return good
        if panel and obj.get("kind") == PANEL_KIND and not (self.human_only or self.panel_barred):
            return self.review_panel(obj, label, gid) and good
        if obj.get("kind") != "multimodal_model" or self.human_only:
            self.add(gid, label + ": reviewer type unvalidated or existing contract requires a person")
            return False
        cap = self.doc(gid, obj.get("capability"), "eav.reviewer-capability/1", label + " capability")
        self.decision(gid, cap.get("validation"), label + " capability validation")
        required = {"video", "audio", "image", "text"}
        modes = cap.get("modalities")
        if cap.get("reviewer_id") != obj["by"] or not isinstance(modes, list) or not required.issubset(modes):
            self.add(gid, label + ": capability lacks actual full AV/image/text inputs")
        for key in ("provider", "model", "version"):
            if not _text(obj.get(key)) or obj[key] != cap.get(key) or obj[key].casefold() in ("unknown", "latest", "main"):
                self.add(gid, label + ": model identity/version not capability-bound")
        if cap.get("full_video_input") is not True or cap.get("full_audio_input") is not True:
            self.add(gid, label + ": capability supports only sampled or incomplete AV")
        # Reuse the integration owner's existing capability policy; a title-local
        # self-declared model capability is never enough to accept the final film.
        policy, error = self.reader.json("@repo/skills/earnalism-audiovisual/references/provider-spend-policy.json", "eav.provider-spend-policy/1")
        rv = (((policy or {}).get("providers") or {}).get(obj.get("provider")) or {}).get("review")
        entry = ((rv or {}).get("models") or {}).get(obj.get("model")) if isinstance(rv, dict) else None
        if (error or not isinstance(rv, dict) or (rv.get("capability_gate") or {}).get("enforced") is not True
                or not isinstance(entry, dict) or entry.get("ledger_model_version") != obj.get("version")):
            self.add(gid, label + ": model/version absent from canonical capability policy")
        else:
            approved = entry.get("capability")
            for mode in sorted(required):
                control = approved.get(mode) if isinstance(approved, dict) else None
                if (not isinstance(control, dict) or control.get("status") != "validated"
                        or not control.get("relied_on_for") or not _text(control.get("record"))):
                    self.add(gid, label + ": canonical known-answer capability missing for " + mode)
                    continue
                ref = {"path": "@repo/" + control["record"], "sha256": control.get("record_sha256")}
                body = self.bytes(gid, ref, label + " canonical " + mode + " controls")
                if not isinstance(body, bytes) or str(obj.get("model")).encode() not in body:
                    self.add(gid, label + ": canonical control evidence does not bind the reviewed model")
        return good

    def run(self):
        try:
            pub, _ = self.reader.json("rights/publication-contract.json", SCHEMA)
        except Exception:
            pub = None
        if not isinstance(pub, dict) or pub.get("schema") != SCHEMA:
            for gid in GATES:
                self.add(gid, "publication contract missing or malformed")
            return
        for gid in GATES:
            self.evidence(gid, "rights/publication-contract.json")
        if not isinstance(self.film_sha, str) or not SHA.fullmatch(self.film_sha) or pub.get("film_sha256") != self.film_sha:
            for gid in GATES:
                self.add(gid, "publication contract does not bind this exact master")
        if not self.regions(self.active):
            self.add("regions.eligibility", "active website regions malformed (not social distribution scope)")
        if not _text(pub.get("producer")):
            self.add("prove.verdict", "producer identity missing")
        elif _text(getattr(self.reader, "producer", None)) and pub["producer"] != self.reader.producer:
            self.add("prove.verdict", "the contract's producer is not the producer rights/assets.json declares")   # CR8-04
        self.issues(pub.get("issues"))
        if pub.get("automatic_disputes") is not False:
            self.add("assets.rights", "automatic disputes are forbidden", "FAIL" if pub.get("automatic_disputes") is True else "HOLD")
        package = pub.get("package")
        if not isinstance(package, dict) or set(package) != set(ROLES):
            self.add("prove.verdict", "package must contain exactly six roles")
            package = package if isinstance(package, dict) else {}
        hashes = {}
        for role in ROLES:
            h = self.ref("prove.verdict", package.get(role), "package " + role)
            if h:
                hashes[role] = h
                artifact = {"path": package[role]["path"], "sha256": h}
                for key in ("duration_s", "language", "format", "mime"):
                    if key in package[role]:
                        value = package[role][key]
                        if (key == "duration_s" and not _number(value)) or (key != "duration_s" and not _text(value)):
                            self.add("prove.verdict", role + ": malformed stated artifact " + key)
                        else:
                            artifact[key] = value
                self.publication["artifacts"][role] = artifact
        if hashes.get("video") != self.film_sha:
            self.add("prove.verdict", "package video differs from the exact master")
        package_sha = _hash(hashes) if len(hashes) == len(ROLES) else None
        video = package.get("video")
        self.film_duration = video.get("duration_s") if isinstance(video, dict) else None
        self.publication["package_sha256"] = package_sha
        meta = self.doc("disclosure.attribution", pub.get("metadata"), "eav.publication-metadata/1", "metadata")
        meta_sha = (pub.get("metadata") or {}).get("sha256") if meta else None
        self.publication["metadata_record_sha256"] = meta_sha
        if meta.get("film_sha256") != self.film_sha or meta.get("role_sha256") != {k: hashes.get(k) for k in METADATA_ROLES}:
            self.add("disclosure.attribution", "metadata does not bind current master and all four metadata role hashes")
        expected_attributes = {r: {k: v for k, v in artifact.items() if k in ("language", "format", "mime")} for r, artifact in self.publication["artifacts"].items() if any(k in artifact for k in ("language", "format", "mime"))}
        if meta.get("artifact_metadata", {}) != expected_attributes:
            self.add("disclosure.attribution", "caption language/format or thumbnail MIME differs from hashed metadata")
        destinations = self.destinations(meta, package)
        self.publication["distribution"] = destinations
        note_distribution(self.reader, destinations)
        self.publication["targets"] = [{"platform": d["platform"], "channel_id": d["account_id"], "metadata_sha256": d["metadata_sha256"]} for d in destinations]
        payload_hashes = {d["platform"] + ":" + d["account_id"]: d["metadata_sha256"] for d in destinations}
        self.publication["payload_sha256_by_target"] = payload_hashes
        self.publication["platforms"] = sorted({d["platform"] for d in destinations})
        if len(destinations) == 1:
            self.publication["platform"] = destinations[0]["platform"]
            self.publication["channel_id"] = destinations[0]["account_id"]
            self.publication["metadata_sha256"] = destinations[0]["metadata_sha256"]
        self.policies(pub.get("policies"), meta.get("destinations"))
        self.monitoring(pub.get("monitoring"), payload_hashes)
        self.audio(pub.get("audio_provenance"), package)
        contract = self.doc("prove.verdict", pub.get("acceptance_contract"), "eav.prove-contract/1", "acceptance contract")
        self.human_only = contract.get("human_only_review") is True or (isinstance(contract.get("review_requirements"), dict) and contract["review_requirements"].get("human_only") is True) or any(isinstance(row, dict) and row.get("mandatory") is True and row.get("human_only") is True for row in contract.get("requirements", []) if isinstance(contract.get("requirements"), list))
        self.panel_barred = not contract or _asks_person(contract)
        assets = self.doc("assets.rights", pub.get("assets_record"), "eav.asset-rights/1", "asset ledger", "rights/assets.json")
        clearance = self.doc("script.ownership", pub.get("script_clearance"), "eav.script-clearance/1", "script clearance", "rights/script-clearance.json")
        bom = self.doc("assets.rights", pub.get("inventory"), "eav.publication-inventory/1", "inventory")
        used_source_ids = {item.get("id") for item in bom.get("assets", []) if isinstance(item, dict)} if isinstance(bom.get("assets"), list) else set()
        source_categories = pub.get("categories") if isinstance(pub.get("categories"), list) else []
        source_assets = assets.get("assets") if isinstance(assets.get("assets"), list) else []
        source_required = (any(category in ("literature", "mythology") for category in source_categories)
                           or any(isinstance(row, dict) and row.get("id") in used_source_ids and row.get("kind") in ("book", "translation")
                                  for row in source_assets))
        self.script(clearance, destinations, source_required=source_required, producer=pub.get("producer"))
        self.inventory(bom, assets, hashes, package_sha, pub.get("producer"), destinations)
        description_bytes = self.bytes("disclosure.attribution", package.get("description"), "final description credits")
        description_text = description_bytes.decode("utf-8") if isinstance(description_bytes, bytes) else ""
        used_ids = {row.get("id") for row in bom.get("assets", []) if isinstance(row, dict)}
        for asset in assets.get("assets", []) if isinstance(assets.get("assets"), list) else []:
            if not isinstance(asset, dict) or asset.get("id") not in used_ids:
                continue
            credit = asset.get("attribution")
            if credit and (not isinstance(credit, str) or credit not in description_text):
                self.add("disclosure.attribution", str(asset.get("id")) + ": required credit missing from actual final description")
            credits = asset.get("required_credits", [])
            if not isinstance(credits, list):
                self.add("disclosure.attribution", str(asset.get("id")) + ": required credits must be a placement list")
                credits = []
            for required in credits:
                if (not isinstance(required, dict) or not _text(required.get("text"))
                        or required.get("placement") not in ("description", "on_screen", "end_card")):
                    self.add("disclosure.attribution", "required credit text/placement malformed")
                    continue
                if required["placement"] == "description" and required["text"] not in description_text:
                    self.add("disclosure.attribution", "required final-description credit absent")
                if required["placement"] in ("on_screen", "end_card"):
                    placement = required["placement"]
                    final_review = pub.get("independent_review") or {}
                    observations = final_review.get("credit_observations", []) if isinstance(final_review, dict) else []
                    if isinstance(final_review, dict) and final_review.get("kind") == PANEL_KIND:
                        observations = []            # a sampled review cannot attest all required frames
                    if not isinstance(observations, list) or not any(isinstance(o, dict)
                            and o.get("text") == required["text"] and o.get("asset_sha256") == asset.get("sha256")
                            and o.get("film_sha256") == self.film_sha and o.get("all_required_frames") is True
                            and o.get("used_in") == asset.get("used_in")
                            and (o.get("placement") == placement if placement == "end_card"
                                 else o.get("placement", "on_screen") == placement) for o in observations):
                        self.add("disclosure.attribution", "required " + ("end-card credit" if placement == "end_card" else "on-screen credit/caption")
                                 + " lacks exact-master all-required-frames review")
            url = asset.get("source_url")
            host = urlsplit(url).hostname if isinstance(url, str) else None
            if asset.get("agency") == "NASA" or host == "nasa.gov" or host and host.endswith(".nasa.gov"):
                disclaimer = asset.get("non_endorsement")
                self.decision("disclosure.attribution", disclaimer, "NASA attribution/non-endorsement and authentic/derived representation")
                if (not isinstance(disclaimer, dict) or not _text(disclaimer.get("line"))
                        or disclaimer["line"] not in description_text or disclaimer.get("package_sha256") != package_sha):
                    self.add("disclosure.attribution", "NASA use requires the reviewed non-endorsement/representation line in this exact package")
        if re.search(r"all\s+rights\s+reserved|exclusiv(?:e|ely)\s+owned", description_text, re.I):
            claims = pub.get("copyright_notice_review")
            self.decision("script.ownership", claims, "scoped copyright notice")
            if not isinstance(claims, dict) or claims.get("package_sha256") != package_sha or claims.get("unsupported_exclusive_claims") is not False:
                self.add("script.ownership", "broad ownership notice lacks exact-package, supported scope assessment")
        if pub.get("content_id_registration") is True or pub.get("automated_rights_claims") is True:
            self.add("assets.rights", "Content ID registration/automated claims require a separate supported authority and implemented route; no automatic action is authorized")
        disclosure, disclosure_error = self.reader.json("rights/disclosure.json", "eav.disclosure/1")
        self.evidence("disclosure.attribution", "rights/disclosure.json")
        if disclosure_error:
            self.add("disclosure.attribution", "actual synthetic disclosure record missing or malformed")
        if self.required_ai_voice_sources and (disclosure or {}).get("synthetic_voice") is not True:
            self.add("disclosure.attribution", "known model narration contradicts synthetic_voice disclosure", "FAIL")
        synthetic = self.ai_present or any((disclosure or {}).get(field) is True for field in ("synthetic_voice", "synthetic_music_or_sound"))
        for d in meta.get("destinations", []) if isinstance(meta.get("destinations"), list) else []:
            check = ((d.get("checks") or {}).get("ai_disclosure") or {}) if isinstance(d, dict) else {}
            if check.get("uses_ai") is not self.ai_present:
                self.add("disclosure.attribution", "AI assessment contradicts the used-asset provenance", "FAIL" if check.get("uses_ai") is False and self.ai_present else "HOLD")
            if check.get("selected") is False and (synthetic or check.get("uses_ai") is True):
                self.add("disclosure.attribution", "known AI or synthetic media disclosure omitted", "FAIL")
        cats = pub.get("categories")
        if not isinstance(cats, list) or not cats or any(c not in CATEGORIES for c in cats) or len(cats) != len(set(cats)):
            self.add("script.facts", "editorial categories malformed or absent")
            cats = []
        editorial = pub.get("editorial")
        for category in cats:
            assessment = editorial.get(category) if isinstance(editorial, dict) else None
            self.decision("script.facts", assessment, category + " editorial review")
            expected = "original_fiction" if category in ("literature", "mythology") and clearance.get("copyright_basis") == "original_fiction" else REPRESENTATION[category]
            if not isinstance(assessment, dict) or assessment.get("representation") != expected:
                self.add("script.facts", category + ": facts, assumptions, reconstruction, tradition or fiction not distinguished")
                continue
            sources = assessment.get("source_citations")
            if not isinstance(sources, list) or not sources:
                self.add("script.facts", category + ": source citations missing")
            else:
                for source in sources:
                    self.ref("script.facts", source, category + " factual/source citation")
            self.ref("script.facts", assessment.get("audience_signposting"), category + " viewer-facing representation/signposting review")
        context = pub.get("context")
        context = context if isinstance(context, dict) else {}
        child = context.get("child_safety")
        depicts_children = child.get("depicts_children") if isinstance(child, dict) else None
        if type(depicts_children) is not bool:
            self.add("prove.verdict", "child-safety review must state typed depicts_children")
        audiences = [((d.get("checks") or {}).get("audience") or {}).get("classification")
                     for d in meta.get("destinations", []) if isinstance(d, dict)] if isinstance(meta.get("destinations"), list) else []
        cultural = any(REPRESENTATION.get(category) in ("fictional_adaptation", "identified_tradition_or_retelling",
                       "history_with_labelled_reconstruction", "attributed_argument_or_interpretation") for category in cats)
        mandatory = {"cultural", "religion"} if cultural else set()
        if depicts_children is True or any(audience != "adult" for audience in audiences):
            mandatory.add("child_safety")
        for topic in CONTEXT:
            obj = context.get(topic)
            self.independent(obj, pub.get("producer"), topic + " independent context review", na=topic not in mandatory, panel=True)
            if isinstance(obj, dict) and obj.get("status") in ("PASS", "N/A"):
                groups, findings = obj.get("communities_and_practices"), obj.get("findings")
                dispositions = ("not_applicable",) if obj["status"] == "N/A" else ("no_material_issue", "resolved_for_candidate")
                if obj["status"] == "N/A" and (not _text(obj.get("reason")) or obj["reason"].strip().casefold() in ("n/a", "na", "none", "unknown", "not applicable")):
                    self.add("prove.verdict", topic + ": candidate-specific N/A applicability reason required")
                if (not isinstance(groups, list) or not groups or not all(_text(x) for x in groups)
                        or not _text(obj.get("reviewer_competence")) or not isinstance(findings, list)
                        or not findings or not all(_text(x) for x in findings)
                        or obj.get("disposition") not in dispositions
                        or obj.get("film_sha256") != self.film_sha or obj.get("package_sha256") != package_sha):
                    self.add("prove.verdict", topic + ": meaningful candidate-bound context findings/competence/disposition missing")
        review = pub.get("independent_review")
        self.independent(review, pub.get("producer"), "final package review", panel=True)
        if not isinstance(review, dict):
            return
        for field, expected in (("film_sha256", self.film_sha), ("package_sha256", package_sha), ("metadata_record_sha256", meta_sha), ("reviewed_payload_sha256", payload_hashes), ("reviewed_role_sha256", hashes)):
            if expected is None or review.get(field) != expected:
                self.add("prove.verdict", "final review does not bind " + field)
        if review.get("metadata_sha256") is not None and review["metadata_sha256"] != meta_sha:   # CR10-07: not read, so it may not mislead
            self.add("prove.verdict", "final review names a metadata_sha256 that is not the metadata record's")
        coverage = review.get("coverage")
        for role, method in (("video", "full_playback"), ("audio", "full_listen")):
            declared = package.get(role)
            duration = declared.get("duration_s") if isinstance(declared, dict) else None
            c = coverage.get(role) if isinstance(coverage, dict) else None
            if review.get("kind") == PANEL_KIND and role == "video":     # sampled frames: never a claim of full playback
                rest = c.get("uninspected") if isinstance(c, dict) else None
                if (not _number(duration) or not isinstance(c, dict) or c.get("method") != "sampled_analysis"
                        or c.get("duration_s") != duration or "observed_s" in c or not _text(c.get("sampling"))
                        or not isinstance(rest, list) or not rest or not all(_text(x) for x in rest)):
                    self.add("prove.verdict", "video: sampled analysis needs its sampling and uninspected parts stated, and no playback claim")
                continue
            if review.get("kind") in ("multimodal_model", PANEL_KIND):
                method = "full_video_analysis" if role == "video" else "full_audio_analysis"
            if not _number(duration) or not isinstance(c, dict) or c.get("method") != method or c.get("duration_s") != duration or not _number(c.get("observed_s")) or c["observed_s"] < duration:
                self.add("prove.verdict", role + ": full actual playback/listen coverage not established")

    def destinations(self, meta, package):
        ds = meta.get("destinations")
        out, seen = [], set()
        if not isinstance(ds, list) or not ds:
            self.add("regions.eligibility", "no publication destinations")
            return out
        for d in ds:
            if not isinstance(d, dict):
                self.add("regions.eligibility", "malformed destination")
                continue
            platform, account = d.get("platform"), d.get("account_id")
            if platform not in ("youtube", "instagram") or not isinstance(account, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", account) or (platform, account) in seen:
                self.add("regions.eligibility", "unknown/duplicate platform or missing account")
                continue
            seen.add((platform, account))
            payload_sha = self.payload(d, package)
            visibility = d.get("visibility")
            if visibility not in (("public", "unlisted", "private") if platform == "youtube" else ("public", "private")):
                self.add("regions.eligibility", platform + ": unsupported visibility")
            dist = d.get("distribution")
            dist = dist if isinstance(dist, dict) else {}
            scope, areas = dist.get("scope"), dist.get("territories")
            if scope == "WORLDWIDE" and areas == []:
                pass
            elif scope == "RESTRICTED" and self.regions(areas):
                cap, applied = dist.get("capability"), dist.get("applied")
                self.decision("regions.eligibility", cap, platform + " geographic capability")
                self.decision("regions.eligibility", applied, platform + " applied geographic restriction")
                wanted = "youtube_content_manager" if platform == "youtube" else "platform_confirmed_geoblock"
                if not isinstance(cap, dict) or cap.get("available") is not True or cap.get("kind") != wanted or cap.get("account_id") != account:
                    self.add("regions.eligibility", platform + ": actual account geoblock capability not proved")
                if not isinstance(applied, dict) or applied.get("account_id") != account or applied.get("film_sha256") != self.film_sha or applied.get("metadata_sha256") != payload_sha or applied.get("territories") != areas:
                    self.add("regions.eligibility", platform + ": saved geoblock not bound to exact package/account/territories")
            else:
                why = _territory_problem(areas) if scope == "RESTRICTED" else None
                if why:
                    self.add("regions.eligibility", platform + ": destination territory " + why)
                self.add("regions.eligibility", platform + ": unknown distribution (public/unlisted may be worldwide)")
                scope, areas = "WORLDWIDE", []
            out.append({"platform": platform, "account_id": account, "visibility": visibility, "scope": "WORLDWIDE" if scope == "WORLDWIDE" else "RESTRICTED", "territories": areas, "metadata_sha256": payload_sha})
            checks = d.get("checks") if isinstance(d.get("checks"), dict) else {}
            for name in ("ai_disclosure", "audience", "age_restriction", "advertiser_suitability", "originality", "copyright_claims"):
                gid = "script.originality" if name == "originality" else "assets.rights" if name == "copyright_claims" else "disclosure.attribution" if name in ("ai_disclosure", "audience", "age_restriction") else "prove.verdict"
                obj = checks.get(name)
                self.decision(gid, obj, platform + " " + name)
                if not isinstance(obj, dict) or obj.get("payload_sha256") != payload_sha:
                    self.add(gid, platform + " " + name + ": review not bound to the actual upload payload")
            ai = checks.get("ai_disclosure")
            if not isinstance(ai, dict) or type(ai.get("required")) is not bool or type(ai.get("selected")) is not bool or not _text(ai.get("reason")) or type(ai.get("uses_ai")) is not bool:
                self.add("disclosure.attribution", platform + ": AI assessment needs typed uses_ai/required/selected and a reason")
            elif ai["required"] and not ai["selected"]:
                self.add("disclosure.attribution", platform + ": required AI disclosure omitted", "FAIL")
            aud = checks.get("audience")
            if (not isinstance(aud, dict) or aud.get("classification") not in ("general", "teen", "adult", "child_directed", "mixed_child_directed")
                    or not _text(aud.get("reason"))):
                self.add("disclosure.attribution", platform + ": per-video audience classification and rationale not stated")
            age = checks.get("age_restriction")
            if not isinstance(age, dict) or type(age.get("selected")) is not bool:
                self.add("disclosure.attribution", platform + ": age restriction assessment not typed")
            if platform == "youtube":
                kids = checks.get("made_for_kids")
                self.decision("disclosure.attribution", kids, "youtube made_for_kids")
                if not isinstance(kids, dict) or kids.get("payload_sha256") != payload_sha:
                    self.add("disclosure.attribution", "youtube audience review not bound to actual upload payload")
                if not isinstance(kids, dict) or type(kids.get("selected")) is not bool:
                    self.add("disclosure.attribution", "youtube: made_for_kids selection missing")
                elif isinstance(aud, dict) and aud.get("classification") in ("general", "teen", "adult", "child_directed", "mixed_child_directed") and kids["selected"] != (aud["classification"] in ("child_directed", "mixed_child_directed")):
                    self.add("disclosure.attribution", "youtube: child-directed decision contradicts upload setting", "FAIL")
            requested = d.get("monetization_requested")
            self.decision("prove.verdict", checks.get("monetization"), platform + " monetization", na=requested is False)
            monetization = checks.get("monetization")
            if not isinstance(monetization, dict) or monetization.get("payload_sha256") != payload_sha:
                self.add("prove.verdict", platform + ": monetization review not payload-bound")
            if type(requested) is not bool:
                self.add("prove.verdict", platform + ": monetization action not stated")
            elif requested:
                self.monetisation_requested.add(platform)
                m = checks.get("monetization")
                if not isinstance(m, dict) or m.get("admitted") is not True or m.get("account_id") != account or not _text(m.get("program")):
                    self.add("prove.verdict", platform + ": requested monetization lacks actual program/account admission")
        return out

    def payload(self, destination, package):
        """Hash the exact dispatcher payload, never the evidence/review wrapper."""
        gid, platform = "disclosure.attribution", destination.get("platform")
        payload = destination.get("payload")
        if not isinstance(payload, dict) or not payload:
            self.add(gid, str(platform) + ": actual upload payload absent")
            return None
        digest = _hash(payload)
        texts = {}
        for role in ("title", "description"):
            raw = self.bytes(gid, package.get(role), role + " actual text")
            try:
                texts[role] = raw.decode("utf-8") if raw is not None else None
            except UnicodeError:
                texts[role] = None
                self.add(gid, role + ": text is not UTF-8")
        checks = destination.get("checks") if isinstance(destination.get("checks"), dict) else {}
        if platform == "youtube":
            keys = {"title", "description", "categoryId", "defaultLanguage", "tags", "containsSyntheticMedia", "selfDeclaredMadeForKids", "privacyStatus"}
            if set(payload) != keys:
                self.add(gid, "youtube: payload differs from youtube_release metadata fields")
            if payload.get("containsSyntheticMedia") is False:
                self.add(gid, "youtube: standing house synthetic-content disclosure must be selected", "FAIL")
            for role in texts:
                if texts[role] is None or payload.get(role) != texts[role]:
                    self.add(gid, "youtube: actual " + role + " text differs from upload payload")
            for field, check in (("containsSyntheticMedia", "ai_disclosure"), ("selfDeclaredMadeForKids", "made_for_kids")):
                reviewed = checks.get(check)
                if type(payload.get(field)) is not bool or not isinstance(reviewed, dict) or payload[field] is not reviewed.get("selected"):
                    self.add(gid, "youtube: " + field + " contradicts reviewed decision", "FAIL" if type(payload.get(field)) is bool and isinstance(reviewed, dict) and type(reviewed.get("selected")) is bool else "HOLD")
            if payload.get("privacyStatus") != destination.get("visibility"):
                self.add(gid, "youtube: actual privacy flag differs from reviewed visibility", "FAIL")
            if not isinstance(payload.get("categoryId"), str) or not re.fullmatch(r"[0-9]+", payload["categoryId"]) or not isinstance(payload.get("defaultLanguage"), str) or not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", payload["defaultLanguage"]):
                self.add(gid, "youtube: category/language absent or malformed")
            tags = payload.get("tags")
            if not isinstance(tags, list) or not tags or any(not _text(t) for t in tags):
                self.add(gid, "youtube: explicit tags absent or malformed")
            age = checks.get("age_restriction")
            if isinstance(age, dict) and age.get("selected") is True:
                applied = age.get("applied")
                self.decision(gid, applied, "youtube actual age restriction")
                if not isinstance(applied, dict) or applied.get("payload_sha256") != digest or applied.get("film_sha256") != self.film_sha:
                    self.add(gid, "youtube: 18+ restriction is not applied by this upload payload")
        elif platform == "instagram":
            # Instagram dispatch validation remains the adapter's responsibility. Explicit
            # caption spans bind both reviewed text files without inventing a separator.
            caption, spans = payload.get("caption"), destination.get("caption_text_spans")
            ranges = []
            for role in texts:
                span = spans.get(role) if isinstance(spans, dict) else None
                if not isinstance(caption, str) or not isinstance(span, list) or len(span) != 2 or any(type(x) is not int for x in span) or not 0 <= span[0] < span[1] <= len(caption) or texts[role] is None or caption[span[0]:span[1]] != texts[role]:
                    self.add(gid, "instagram: " + role + " is not bound to actual caption text")
                else:
                    ranges.append(span)
            if len(ranges) == 2 and max(ranges[0][0], ranges[1][0]) < min(ranges[0][1], ranges[1][1]):
                self.add(gid, "instagram: title/description caption bindings overlap")
        return digest

    def audio(self, ref, package):
        gid = "narration.verification"
        doc = self.doc(gid, ref, "eav.master-audio-extraction/1", "master audio extraction")
        self.decision(gid, doc.get("verification"), "actual audio extraction verification")
        video, audio = package.get("video"), package.get("audio")
        if not isinstance(video, dict) or not isinstance(audio, dict):
            self.add(gid, "package AV references incomplete")
            return
        for name, expected in (("video", video), ("audio", audio)):
            value = doc.get(name)
            if not isinstance(value, dict) or any(value.get(k) != expected.get(k) for k in ("path", "sha256")):
                self.add(gid, name + ": extraction provenance not bound to exact package artifact")
            self.ref(gid, value, name + " extraction input/output")
        a, b = doc.get("master_pcm_sha256"), doc.get("extracted_pcm_sha256")
        if not isinstance(a, str) or not SHA.fullmatch(a) or a != b or doc.get("method") != "decoded_master_audio" or not _text(doc.get("tool_version")):
            self.add(gid, "audio is not a verified extraction of the exact master audio stream")
        n, m, rate = doc.get("master_audio_samples"), doc.get("audio_samples"), doc.get("sample_rate_hz")
        if type(n) is not int or n <= 0 or n != m or type(rate) is not int or rate <= 0:
            self.add(gid, "master/extracted audio sample provenance missing or different")
        else:
            if not _number(audio.get("duration_s")) or abs(audio["duration_s"] - n / rate) > 1 / rate:
                self.add(gid, "declared audio duration differs from verified sample provenance")
        if doc.get("video_duration_s") != video.get("duration_s"):
            self.add(gid, "declared video duration differs from extraction/probe provenance")
        verification = doc.get("verification")
        if not isinstance(verification, dict) or verification.get("film_sha256") != self.film_sha or verification.get("audio_sha256") != audio.get("sha256") or verification.get("master_pcm_sha256") != a:
            self.add(gid, "audio verification decision not bound to master/extracted bytes")

    def monitoring(self, obj, payload_hashes):
        gid = "prove.verdict"
        if not isinstance(obj, dict):
            self.add(gid, "publication monitor/event intake receipt missing")
            return
        events = obj.get("events")
        if not isinstance(events, dict) or events.get("path") != "rights/publication-events.jsonl":
            self.add(gid, "monitor must pin rights/publication-events.jsonl")
        raw = self.bytes(gid, events, "publication events")
        if raw is not None:
            try:
                rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
                previous, ids, latest, kinds = "0" * 64, set(), {}, {}
                for row in rows:
                    if not isinstance(row, dict) or not _text(row.get("id")) or row["id"] in ids or not _text(row.get("issue_id")) or row.get("previous_sha256") != previous or row.get("event_sha256") != _hash({k: v for k, v in row.items() if k != "event_sha256"}):
                        raise ValueError("event chain malformed")
                    ids.add(row["id"])
                    issue = row["issue_id"]
                    if issue in kinds and kinds[issue] != row.get("kind"):
                        raise ValueError("issue kind changed")
                    kinds[issue] = row.get("kind")
                    if row.get("state") == "resolved":
                        review = row.get("review")
                        if row.get("resolution") not in ("rights_verified", "withdrawn_by_claimant", "correction_verified", "nonmaterial_change_verified", "authorized_legal_disposition") or not isinstance(review, dict) or review.get("lawful_disposition") is not True or not _text(review.get("reason")) or not self.decision(gid, review, "lawful event resolution"):
                            self.add(gid, "event resolution lacks its own lawful disposition evidence")
                            previous = row["event_sha256"]
                            continue
                    latest[issue] = row
                    previous = row["event_sha256"]
                self.issues(list(latest.values()))
                for row in rows:
                    if not isinstance(row, dict) or not _text(row.get("id")):
                        self.add(gid, "publication event id malformed")
                    else:
                        self.date(gid, row.get("at"), "publication event")
                # Historical rollback detection still needs root's canonical checkpoint.
                # This pure verifier validates the supplied append-only predecessor chain.
            except (ValueError, UnicodeError):
                self.add(gid, "publication event JSONL malformed")
        receipt = self.doc(gid, obj.get("receipt"), "eav.publication-monitor/1", "monitor receipt")
        self.decision(gid, receipt.get("review"), "monitor receipt review")
        checked = self.date(gid, receipt.get("checked_at"), "monitor checked")
        until = self.deadline(gid, receipt.get("valid_until"), "monitor")
        if receipt.get("film_sha256") != self.film_sha or receipt.get("payload_sha256_by_target") != payload_hashes or receipt.get("events_sha256") != (events.get("sha256") if isinstance(events, dict) else None):
            self.add(gid, "monitor receipt does not bind exact film/payloads/current event bytes")
        sources, observed, observation_times = receipt.get("sources"), set(), []
        if not isinstance(sources, list) or not sources:
            self.add(gid, "monitor observation source receipts missing")
        else:
            for source in sources:
                if not isinstance(source, dict) or not _text(source.get("platform")) or not _text(source.get("account_id")) or not _text(source.get("method")) or source.get("method") in ("planned", "unknown", "not_run") or not _text(source.get("limitations")):
                    self.add(gid, "monitor source method/limitations absent")
                    continue
                self.ref(gid, source.get("evidence"), "actual monitor observation")
                observation_times.append(self.date(gid, source.get("performed_at"), "monitor observation performed"))
                observed.add(source["platform"] + ":" + source["account_id"])
            if set(payload_hashes) != observed:
                self.add(gid, "monitor sources do not cover the actual destination accounts")
        recurrence = receipt.get("recurrence")
        if not isinstance(recurrence, dict):
            self.add(gid, "recurring monitor mechanism evidence missing")
            return
        self.ref(gid, recurrence.get("evidence"), "recurring mechanism evidence")
        self.decision(gid, recurrence.get("review"), "recurring mechanism review")
        due, cadence = _time(recurrence.get("next_due")), recurrence.get("cadence_seconds")
        if not _text(recurrence.get("mechanism")) or recurrence.get("armed") is not True or not _number(cadence) or not checked or not until or not due or not self.now < due <= until or due > checked + timedelta(seconds=cadence):
            self.add(gid, "recurring monitor cadence/next due/arming not evidenced")
        if checked and _number(cadence) and any(t is None or not timedelta(0) <= checked - t <= timedelta(seconds=cadence) for t in observation_times):
            self.add(gid, "monitor source observations are stale or later than the monitor receipt")
        if due is not None:
            self.deadlines.append(due)
        self.publication["monitoring"] = {"method_limitations": [x.get("limitations") for x in sources if isinstance(x, dict)] if isinstance(sources, list) else [], "events_sha256": events.get("sha256") if isinstance(events, dict) else None, "receipt_sha256": obj.get("receipt", {}).get("sha256") if isinstance(obj.get("receipt"), dict) else None}

    def policies(self, rows, destinations):
        known, coverage = set(), {}
        if not isinstance(rows, list) or not rows:
            self.add("disclosure.attribution", "policy snapshots/revalidation absent")
            rows = []
        for p in rows:
            if not isinstance(p, dict) or not _text(p.get("id")) or p["id"] in known:
                self.add("disclosure.attribution", "malformed/duplicate policy receipt")
                continue
            known.add(p["id"])
            coverage[p["id"]] = p
            label = "policy " + p["id"]
            self.ref("disclosure.attribution", p.get("snapshot"), label)
            self.decision("disclosure.attribution", p.get("review"), label)
            fetched = self.date("disclosure.attribution", p.get("fetched_at"), label + " fetched")
            checked = self.date("disclosure.attribution", p.get("revalidated_at"), label + " revalidated")
            until = self.deadline("disclosure.attribution", p.get("valid_until"), label)
            days = p.get("revalidate_within_days")
            if type(days) is not int or not 1 <= days <= MAX_POLICY_DAYS or not fetched or not checked or checked < fetched or not until or not checked <= self.now <= until or until - checked > timedelta(days=days) or self.now - checked > timedelta(days=days):
                self.add("disclosure.attribution", label + ": fresh bounded revalidation not established")
            url = p.get("url")
            if not isinstance(url, str) or not re.match(r"^https://(?:support\.google\.com|www\.youtube\.com|about\.fb\.com|(?:www\.|srt\.)?facebook\.com|help\.instagram\.com|www\.meta\.com|transparency\.meta\.com)/", url) or p.get("full_text_verified") is not True:
                self.add("disclosure.attribution", label + ": authoritative full policy body/source not verified")
        for d in destinations if isinstance(destinations, list) else []:
            ps = d.get("policies") if isinstance(d, dict) else None
            if not isinstance(ps, list) or not ps or any(not isinstance(x, str) or x not in known for x in ps):
                self.add("disclosure.attribution", "destination lacks its current policy receipt references")
                continue
            needed = {"copyright", "synthetic", "audience", "ads", "originality", "distribution"}
            if d.get("monetization_requested") is True:
                needed.add("monetization")
            covered = set()
            for key in ps:
                receipt = coverage[key]
                topics, platforms = receipt.get("topics"), receipt.get("platforms")
                if isinstance(topics, list) and all(isinstance(x, str) for x in topics) and isinstance(platforms, list) and d.get("platform") in platforms:
                    covered.update(topics)
            if not needed.issubset(covered):
                self.add("disclosure.attribution", "destination policy topics missing: " + ", ".join(sorted(needed - covered)))

    def issues(self, rows):
        if not isinstance(rows, list):
            self.add("prove.verdict", "issue/correction/change list missing")
            return
        for i, row in enumerate(rows):
            if not isinstance(row, dict) or row.get("kind") not in ("claim", "takedown", "material_correction", "policy_change") or row.get("state") not in ("open", "resolved", "confirmed_violation"):
                self.add("prove.verdict", "malformed issue record")
                continue
            gid = "script.facts" if row["kind"] == "material_correction" else "disclosure.attribution" if row["kind"] == "policy_change" else "assets.rights"
            self.decision(gid, row.get("review"), "issue " + str(i))
            if row["state"] != "resolved":
                self.add(gid, row["kind"] + ": " + row["state"], "FAIL" if row["state"] == "confirmed_violation" else "HOLD")

    def script(self, doc, distribution, source_required=False, producer=None):
        """The script's own decisions: each is judged under its own label, about the script (not the master)."""
        before, self.default_kind = self.default_kind, "script"
        try:
            return self._script(doc, distribution, source_required, producer)
        finally:
            self.default_kind = before

    def _script(self, doc, distribution, source_required=False, producer=None):
        # Commission is a creation route, not evidence that the script is non-AI.
        # Known AI source hashes must reach inventory's existing generation checks.
        gid = "script.ownership"
        script_sha = self.ref(gid, doc.get("script"), "cleared script")
        self.cleared_script_sha = script_sha
        if script_sha:
            self.required_sources.add(script_sha)
        basis = doc.get("copyright_basis")
        source_sha = None
        if source_required and basis not in ("public_domain_adaptation", "licensed_adaptation", "licensed_translation", "original_fiction"):
            self.add(gid, "literary/mythological or book/translation input requires adaptation evidence or independently reviewed original fiction")
        if basis in ("original", "original_fiction"):
            ref = doc.get("original_provenance")
            source = self.doc(gid, ref, "eav.original-script-provenance/1", "original script provenance")
            source_sha = ref.get("sha256") if isinstance(ref, dict) else None
            if basis == "original_fiction":
                original = doc.get("original_fiction_review")
                good = self.independent(original, producer, "original fiction no-prior-source review")
                if (not good or not isinstance(original, dict) or original.get("no_preexisting_source_adapted") is not True
                        or not _text(original.get("reason")) or original.get("script_sha256") != script_sha
                        or original.get("source_record_sha256") != source_sha):
                    self.add(gid, "original fiction lacks independent bound no-preexisting-source determination")
            route = source.get("creation_basis")
            if source.get("script_sha256") != script_sha or route not in ("authorship", "generation", "commission"):
                self.add(gid, "original creation record lacks script binding/provenance route")
            self.decision(gid, source.get("creation_review"), "original authorship/generation/commission provenance")
            self.ref(gid, source.get("creation_receipt"), "actual original creation/commission receipt")
            assisted = source.get("ai_assisted")
            if route == "commission" and type(assisted) is not bool:
                self.add(gid, "commissioned script AI assistance is not typed")
            if route == "generation" or assisted is True:
                if script_sha:
                    self.required_ai_sources.add(script_sha)
                self.ai_present = True
            comparison = source.get("benchmark_comparison")
            self.decision("script.originality", comparison, "benchmark attributes/no-copy comparison")
            if not isinstance(comparison, dict) or comparison.get("script_sha256") != script_sha or comparison.get("attributes_only") is not True or comparison.get("copied_content") is not False or not isinstance(comparison.get("references"), list) or not comparison["references"]:
                self.add("script.originality", "original script lacks bound benchmark-attributes/no-copy comparison")
            else:
                for value in comparison["references"]:
                    self.ref("script.originality", value, "benchmark comparison source")
            if route == "generation":
                for field in ("provider", "model", "version", "actual_plan"):
                    if not _text(source.get(field)) or source[field].casefold() in ("unknown", "latest", "main"):
                        self.add(gid, "original script generation " + field + " unknown")
                self.date(gid, source.get("generated_at"), "original script generation")
                self.decision(gid, source.get("entitlement"), "original script actual-plan entitlement", current_expiry=False)
        elif basis in ("public_domain_adaptation", "licensed_adaptation", "licensed_translation"):
            ref = doc.get("source_record")
            source = self.doc(gid, ref, "eav.adaptation-source/1", "exact adaptation source")
            source_sha = ref.get("sha256") if isinstance(ref, dict) else None
            edition_sha = self.ref(gid, source.get("source"), "exact source edition bytes")
            if edition_sha:
                self.required_sources.add(edition_sha)
            edition = source.get("edition")
            for name in ("id", "title", "author", "language", "publisher", "publication_date"):
                value = edition.get(name) if isinstance(edition, dict) else None
                if not _text(value) or value.casefold() in ("unknown", "unverified"):
                    self.add(gid, "exact source edition " + name + " unidentified")
            first = source.get("first_publication")
            self.decision(gid, first, "source first-publication proof")
            if not isinstance(first, dict) or not _text(first.get("date")) or not isinstance(first.get("territory"), str) or not REGION.fullmatch(first["territory"]):
                self.add(gid, "source first-publication date/territory unidentified")
            author = source.get("author_term")
            self.decision(gid, author.get("review") if isinstance(author, dict) else None, "author term/right proof")
            if not isinstance(author, dict) or not _text(author.get("basis")) or not self.ref(gid, author.get("facts"), "author term facts"):
                self.add(gid, "author term/right basis not evidenced")
            translation = source.get("translation")
            applies = translation.get("applies") if isinstance(translation, dict) else None
            self.decision(gid, translation, "source translation identification", na=applies is False)
            if type(applies) is not bool:
                self.add(gid, "source translation applicability unknown")
            elif applies:
                for name in ("translator", "edition_id", "language"):
                    if not _text(translation.get(name)):
                        self.add(gid, "translation " + name + " unidentified")
                translation_sha = self.ref(gid, translation.get("source"), "exact translation bytes")
                if translation_sha:
                    self.required_sources.add(translation_sha)
                term = translation.get("term")
                self.decision(gid, term.get("review") if isinstance(term, dict) else None, "translator term/right proof")
                if not isinstance(term, dict) or not _text(term.get("basis")):
                    self.add(gid, "translator term/right basis unknown")
                self.ref(gid, term.get("facts") if isinstance(term, dict) else None, "translator term facts")
            elif basis == "licensed_translation":
                self.add(gid, "licensed translation route lacks an identified translation")
            new = source.get("new_matter")
            for name in ("illustrations", "other_new_matter"):
                self.decision(gid, new.get(name) if isinstance(new, dict) else None, "source " + name + " disposition", na=True)
            scope = doc.get("rights_scope")
            if not isinstance(scope, dict) or not _text(scope.get("id")) or source.get("territorial_scope_id") != scope["id"]:
                self.add("regions.eligibility", "source term/grant proof not linked to assessed territorial scope")
            av_basis = "public_domain" if basis == "public_domain_adaptation" else "licensed_grant"
            if source.get("av_rights_basis") != av_basis:
                self.add(gid, "audiovisual rights basis does not match exact source route")
            if basis == "public_domain_adaptation":
                pd = doc.get("public_domain_review")
                self.decision(gid, pd, "public-domain source review")
                if not isinstance(pd, dict) or pd.get("source_record_sha256") != source_sha:
                    self.add(gid, "PD determination does not bind this exact source record")
            else:
                grant = doc.get("adaptation_grant")
                self.decision(gid, grant, "documented audiovisual adaptation/translation grant")
                required = {"audiovisual_adaptation"} | ({"translation"} if basis == "licensed_translation" else set())
                if not isinstance(grant, dict) or not isinstance(grant.get("actions"), list) or not required.issubset(grant["actions"]) or grant.get("source_record_sha256") != source_sha:
                    self.add(gid, "licence lacks exact-source audiovisual adaptation/translation grant")
        else:
            self.add(gid, "script copyright basis unknown")
        for name, gate in (("factual_verification", "script.facts"), ("originality", "script.originality"), ("ownership", gid), ("editorial_approval", "prove.verdict"), ("legal_release", "regions.eligibility")):
            decision = doc.get(name)
            self.decision(gate, decision, "script " + name, subject={
                "decision": name, "script_sha256": script_sha})
            if not isinstance(decision, dict) or decision.get("script_sha256") != script_sha or not source_sha or decision.get("source_record_sha256") != source_sha:
                self.add(gate, "script " + name + ": decision does not bind exact script/source provenance")
        self.scope(doc.get("rights_scope"), distribution, "script")


    def narration_chain(self, row, creation, actual, dependencies, indexed, used):
        """Bind existing selected-takes/assembly records; the join is not an API output."""
        gid, label = "voice.licence", row["id"] + ": narration assembly"
        chain = creation.get("narration")
        if self.narration_master_sha is None:
            self.add(gid, label + ": fixed narration verification master_assembly binding missing")
        if not isinstance(chain, dict):
            self.add(gid, label + ": selected-takes binding missing")
            return
        selection_ref, timing_ref = chain.get("selection"), chain.get("timing")
        selected = self.doc(gid, selection_ref, "earth-stops.takes-selection/2", label + " selection")
        timing = self.doc(gid, timing_ref, "earth-stops.timing/1", label + " timing")
        assembly = self.doc(gid, creation.get("receipt"), "earth-stops.narration-master/1", label + " receipt")
        verification = self.doc(gid, chain.get("verification"), "eav.narration-verification/1",
                                label + " verification", exact_path="voice/narration-verification.json")
        approval = creation.get("verification")
        if not isinstance(approval, dict) or approval.get("narration_sha256") != _hash(dict(chain, assembly=creation.get("receipt"))):
            self.add(gid, label + ": creation approval does not bind selection/assembly verification/timing")
        if not isinstance(selection_ref, dict) or not isinstance(timing_ref, dict):
            return
        if (assembly.get("sha256") != actual
                or assembly.get("takes_file") != selection_ref.get("path")
                or assembly.get("takes_sha256") != selection_ref.get("sha256")
                or assembly.get("timing_file") != timing_ref.get("path")
                or assembly.get("timing_sha256") != timing_ref.get("sha256")
                or not _text(assembly.get("method"))):
            self.add(gid, label + ": output/selection/timing receipt binding differs")
        script = verification.get("script")
        if not isinstance(script, dict) or script.get("sha256") != self.cleared_script_sha:
            self.add(gid, label + ": narration verification differs from cleared script")
        reading = verification.get("reading_copy", script)
        if not isinstance(reading, dict) or selected.get("script") != Path(str(reading.get("path"))).name:
            self.add(gid, label + ": selection differs from verified reading script")
        inputs = timing.get("inputs_sha256")
        def timing_input(ref):
            if not isinstance(inputs, dict):
                self.add(gid, label + ": timing input hashes missing")
                return
            if not self.ref(gid, ref, label + " timing input"):
                return
            try:
                key = self.reader.path(ref["path"]).relative_to(self.reader.repo).as_posix()
            except (TypeError, ValueError, AttributeError):
                key = ref["path"]
            if inputs.get(key) != ref.get("sha256"):
                self.add(gid, label + ": timing does not pin exact input " + ref["path"])
        timing_input(selection_ref)
        timing_input(script)
        if reading != script:
            timing_input(reading)
        choices, takes, heard, passages = (selected.get("selected"), assembly.get("takes"),
                                           verification.get("takes"), timing.get("passages"))
        if (not isinstance(choices, dict) or not choices
                or any(not _text(k) or not _text(v) for k, v in choices.items())
                or not isinstance(takes, list) or not isinstance(heard, list) or not isinstance(passages, list)
                or any(not isinstance(x, dict) for x in takes + heard + passages)):
            self.add(gid, label + ": malformed selected takes/assembly/verification/timing")
            return
        order = sorted(choices)
        take_ids = [key + "-" + choices[key] for key in order]
        if ([x.get("id") for x in takes] != order or [x.get("take") for x in takes] != take_ids
                or [x.get("id") for x in heard] != take_ids or [x.get("id") for x in passages] != order):
            self.add(gid, label + ": ordered selected takes differ across records")
            return
        rate, previous, asset_ids, hashes = assembly.get("sample_rate_hz"), 0, [], set()
        if type(rate) is not int or rate <= 0:
            self.add(gid, label + ": sample rate missing")
            return
        for take, heard_take, passage in zip(takes, heard, passages):
            name, digest = take.get("file"), take.get("mp3_sha256")
            path = str(Path(selection_ref["path"]).parent / name) if _text(name) else None
            ref = {"path": path, "sha256": digest}
            matches = [item for item in used if isinstance(item, dict) and isinstance(item.get("file"), dict)
                       and all(item["file"].get(k) == ref[k] for k in ("path", "sha256"))]
            source = indexed.get(matches[0].get("id"), {}) if len(matches) == 1 else {}
            gen = source.get("generation")
            if (not _text(name) or Path(name).name != name or name != take["take"] + ".mp3"
                    or heard_take.get("path") != path or heard_take.get("sha256") != digest
                    or ("file" in heard_take and heard_take["file"] != path)
                    or not isinstance(digest, str) or digest in hashes
                    or source.get("sha256") != digest or source.get("kind") != "voice"
                    or source.get("ai_generated") is not True or source.get("origin") not in ("ai_generated", "ai_assisted")
                    or not isinstance(gen, dict) or gen.get("model") != selected.get("model_id")):
                self.add(gid, label + ": take bytes/model/unique dependency differ")
            if isinstance(digest, str):
                hashes.add(digest)
            asset_ids.append(source.get("id"))
            timing_input(ref)
            start, end = passage.get("start_ms"), passage.get("end_ms")
            if (type(start) not in (int, float) or type(end) not in (int, float)
                    or not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start
                    or any(type(take.get(k)) is not int for k in ("start_sample", "end_sample", "samples"))
                    or take.get("start_ms_timing") != start
                    or take.get("start_sample") != round(start * rate / 1000)
                    or take.get("end_sample") != round(end * rate / 1000)
                    or take.get("samples") != round((end - start) * rate / 1000)
                    or take.get("start_sample", -1) < previous):
                self.add(gid, label + ": ordered sample placement differs from pinned timing")
            previous = take.get("end_sample") if type(take.get("end_sample")) is int else previous
        if len(asset_ids) != len(dependencies) or set(asset_ids) != set(dependencies):
            self.add(gid, label + ": exact selected take dependency set differs")

    def heard_takes(self, bom, indexed, used, hashes):
        """Every heard input must be a typed, licensed voice in the actual audio graph."""
        gid = "voice.licence"
        narration, _ = self.reader.json("voice/narration-verification.json", "eav.narration-verification/1")
        takes = narration.get("takes") if isinstance(narration, dict) else None
        if not isinstance(takes, list) or not takes:
            self.add(gid, "heard narration takes missing or malformed")
            return {}, False
        items = {x.get("id"): x for x in used if isinstance(x, dict) and _text(x.get("id"))}
        roots = (bom.get("role_assets") or {}).get("audio") if isinstance(bom.get("role_assets"), dict) else None
        closure = set(x for x in roots if isinstance(x, str)) if isinstance(roots, list) else set()
        for _ in range(len(items)):
            more = {dep for key in closure for dep in items.get(key, {}).get("dependencies", [])
                    if isinstance(dep, str)}
            if more <= closure:
                break
            closure.update(more)
        seen_ids, seen_hashes, valid_hashes = set(), set(), set()
        for take in takes:
            if not isinstance(take, dict) or not _text(take.get("id")):
                self.add(gid, "heard narration take lacks a typed id")
                continue
            digest = self.ref(gid, take, "heard take " + take["id"])
            if take["id"] in seen_ids or digest in seen_hashes:
                self.add(gid, "heard narration take ids/bytes are duplicated")
            seen_ids.add(take["id"])
            if digest:
                seen_hashes.add(digest)
                valid_hashes.add(digest)
            generator = take.get("generator", narration.get("generator"))
            mode = generator.get("kind", "model" if generator.get("provider") or generator.get("model") else None) if isinstance(generator, dict) else None
            if mode == "model":
                if digest:
                    self.required_ai_voice_sources.add(digest)
                self.ai_present = True
                if not all(_text(generator.get(key)) for key in ("provider", "model")):
                    self.add(gid, take["id"] + ": typed model generator provider/model missing")
            elif mode == "human":
                if not _text(generator.get("performer")):
                    self.add(gid, take["id"] + ": human recording performer missing")
            elif mode == "script_synthesised":
                if not all(_text(generator.get(key)) for key in ("tool", "tool_version")):
                    self.add(gid, take["id"] + ": deterministic voice generator tool/version missing")
            else:
                self.add(gid, take["id"] + ": narration generator provenance missing or untyped")
            matches = [key for key, item in items.items() if isinstance(item.get("file"), dict)
                       and item["file"].get("path") == take.get("path") and item["file"].get("sha256") == digest
                       and indexed.get(key, {}).get("sha256") == digest]
            if not digest or len(matches) != 1 or matches[0] not in closure or indexed.get(matches[0], {}).get("kind") != "voice":
                self.add(gid, take["id"] + ": heard take needs exactly one used voice row inside audio-role dependencies")
                continue
            row = indexed[matches[0]]
            if mode == "model":
                if row.get("ai_generated") is False or row.get("origin") in ("human_authored", "public_domain"):
                    self.add(gid, take["id"] + ": known model narration falsely labelled human/non-AI", "FAIL")
                elif row.get("ai_generated") is not True or row.get("origin") not in ("ai_generated", "ai_assisted"):
                    self.add(gid, take["id"] + ": model narration requires typed AI origin")
                gen = row.get("generation")
                if not isinstance(gen, dict) or any(gen.get(key) != generator.get(key) for key in ("provider", "model")):
                    self.add(gid, take["id"] + ": heard generator differs from concrete take generation")
            elif mode == "human" and (row.get("ai_generated") is not False or row.get("origin") not in ("human_authored", "third_party_licensed", "public_domain")):
                self.add(gid, take["id"] + ": human narration generator contradicts asset provenance", "FAIL")
            elif mode == "script_synthesised":
                creation = row.get("creation")
                if row.get("ai_generated") is not False or row.get("origin") != "script_synthesised":
                    self.add(gid, take["id"] + ": deterministic narration generator contradicts asset provenance", "FAIL")
                elif not isinstance(creation, dict) or any(creation.get(key) != generator.get(key) for key in ("tool", "tool_version")):
                    self.add(gid, take["id"] + ": deterministic narration generator differs from creation")
        needs_master = len(takes) > 1 or hashes.get("audio") not in valid_hashes
        if needs_master and not isinstance(narration.get("master_assembly"), dict):
            self.add(gid, "multiple or assembled narration takes require fixed master_assembly")
        return narration, needs_master

    def inventory(self, bom, ledger, hashes, package_sha, producer, distribution):
        if bom.get("film_sha256") != self.film_sha or package_sha is None or bom.get("package_sha256") != package_sha:
            self.add("assets.rights", "inventory does not bind this master/package")
        complete = bom.get("completeness_review")
        self.independent(complete, producer, "inventory completeness review", panel=True)
        if not isinstance(complete, dict) or complete.get("film_sha256") != self.film_sha or complete.get("package_sha256") != package_sha or complete.get("assets_sha256") != _hash({"assets": bom.get("assets"), "role_assets": bom.get("role_assets")}):
            self.add("assets.rights", "independent inventory review does not bind this asset/dependency/role list")
        rows, used = ledger.get("assets"), bom.get("assets")
        if not isinstance(rows, list) or not rows or not isinstance(used, list) or not used:
            self.add("assets.rights", "authoritative ledger or used-asset inventory absent")
            return
        note_asset_kinds(self.reader, rows)
        indexed = {}
        for row in rows:
            if not isinstance(row, dict) or not _text(row.get("id")) or row["id"] in indexed:
                self.add("assets.rights", "malformed/duplicate asset ledger row")
                continue
            indexed[row["id"]] = row
            locations = row.get("used_in")
            if row.get("kind") not in ASSET_KINDS or not (_text(locations) or isinstance(locations, list) and locations and all(_text(x) for x in locations)) or isinstance(locations, str) and locations.casefold() in ("unknown", "all", "any"):
                self.add("assets.rights", row["id"] + ": unknown asset kind or concrete use locations absent")
        # Follow known AI voice ancestry across kind labels and deterministic bridges.
        # This is provenance taint, not a requirement to use the Earth adapter.
        narration, needs_narration_master = self.heard_takes(bom, indexed, used, hashes)
        verified_take_hashes = {take.get("sha256") for take in narration.get("takes", [])
                               if isinstance(take, dict) and isinstance(take.get("sha256"), str)} if isinstance(narration, dict) and isinstance(narration.get("takes"), list) else set()
        voice_sources = {key for key, row in indexed.items()
                         if (row.get("kind") == "voice" or isinstance(row.get("sha256"), str) and row["sha256"] in verified_take_hashes)
                         and (row.get("ai_generated") is True or row.get("origin") in ("ai_generated", "ai_assisted")
                              or row.get("sha256") in self.required_ai_voice_sources)}
        voice_ancestry = set(voice_sources)
        for _ in range(len(indexed)):
            more = {key for key, row in indexed.items() if isinstance(row.get("dependencies"), list)
                    and any(isinstance(dep, str) and dep in voice_ancestry for dep in row["dependencies"])}
            if more <= voice_ancestry:
                break
            voice_ancestry.update(more)
        if isinstance(narration, dict) and "master_assembly" in narration:
            self.narration_master_ref = narration["master_assembly"]
            master = self.doc("narration.verification", self.narration_master_ref,
                              "earth-stops.narration-master/1", "fixed narration master assembly")
            digest = master.get("sha256")
            if isinstance(digest, str) and SHA.fullmatch(digest):
                self.narration_master_sha = digest
            else:
                self.add("narration.verification", "fixed narration master output hash missing")
        if needs_narration_master and self.narration_master_sha is None:
            self.add("voice.licence", "required fixed narration master_assembly is missing or invalid")
        ids, dependencies = set(), {}
        for item in used:
            if not isinstance(item, dict) or not _text(item.get("id")) or item["id"] in ids:
                self.add("assets.rights", "malformed/duplicate inventory item")
                continue
            ident = item["id"]
            ids.add(ident)
            row = indexed.get(ident)
            if row is None:
                self.add("assets.rights", ident + ": inventory asset missing from ledger")
                continue
            gid = KIND_GATE.get(row.get("kind"), "assets.rights")
            actual = self.ref(gid, item.get("file"), ident + " inventory bytes")
            if actual is None or actual != row.get("sha256"):
                self.add(gid, ident + ": inventory bytes differ from authoritative ledger")
            ds = item.get("dependencies")
            if not isinstance(ds, list) or any(not _text(x) for x in ds) or len(ds) != len(set(ds)) or ds != row.get("dependencies"):
                self.add(gid, ident + ": dependencies absent or differ from ledger")
                ds = []
            dependencies[ident] = ds
            licence = row.get("licence_evidence")
            self.ref(gid, licence, ident + " licence evidence")
            licence_url = licence.get("url") if isinstance(licence, dict) else None
            parsed = urlsplit(licence_url) if isinstance(licence_url, str) else None
            if not isinstance(licence, dict) or not parsed or parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or not _text(licence.get("issuer")) or licence.get("full_text_verified") is not True or not _text(licence.get("version")):
                self.add(gid, ident + ": authoritative licence source/issuer/body/version not evidenced")
            self.date(gid, licence.get("fetched_at") if isinstance(licence, dict) else None, ident + " licence fetched")
            self.date(gid, row.get("licence_read_at"), ident + " licence read")
            if row.get("commercial_use") != "yes":
                self.add(gid, ident + ": commercial authorization unknown/prohibited", "FAIL" if row.get("commercial_use") == "no" else "HOLD")
            reviews = row.get("rights_reviews") if isinstance(row.get("rights_reviews"), dict) else {}
            for name in ("commercial_authorization", "public_domain_status", "third_party_risk", "exclusive_claims"):
                decision = reviews.get(name)
                self.independent(decision, producer, ident + " " + name, na=name == "public_domain_status", gid=gid,
                                 subject={"decision": name, "asset": ident, "asset_sha256": actual})
                scope = row.get("rights_scope")
                scope_sha = _hash({k: v for k, v in scope.items() if k != "review"}) if isinstance(scope, dict) else None
                licence = row.get("licence_evidence")
                if not isinstance(decision, dict) or decision.get("asset_sha256") != actual or decision.get("licence_sha256") != (licence.get("sha256") if isinstance(licence, dict) else None) or decision.get("rights_scope_sha256") != scope_sha:
                    self.add(gid, ident + " " + name + ": approval does not bind current asset/licence/scope")
                if name == "commercial_authorization" and (not isinstance(decision, dict) or not isinstance(licence, dict) or any(decision.get("licence_" + k) != licence.get(k) for k in ("url", "issuer", "fetched_at", "version"))):
                    self.add(gid, ident + ": authorization lacks actual licence source/issuer/version binding")
            exclusive = row.get("exclusive_claim")
            ex = reviews.get("exclusive_claims")
            result = ex.get("result") if isinstance(ex, dict) else None
            if type(exclusive) is not bool or result not in ("not_claimed", "supported", "unsupported", "unknown") or result == "unknown":
                self.add(gid, ident + ": exclusive-claim review incomplete")
            elif result == "unsupported" or (exclusive and result != "supported") or (not exclusive and result != "not_claimed"):
                self.add(gid, ident + ": unsupported/inconsistent exclusive claim", "FAIL")
            self.scope(row.get("rights_scope"), distribution, ident)
            origin = row.get("origin")
            if origin not in ("human_authored", "ai_generated", "ai_assisted", "script_synthesised", "third_party_licensed", "third_party_published_conditions", "public_domain"):
                self.add(gid, ident + ": asset origin/provenance unknown")
            model_voice_inputs = ident in voice_ancestry and ident not in voice_sources
            known_master = actual is not None and actual == self.narration_master_sha
            if (model_voice_inputs or known_master) and origin in ("human_authored", "public_domain"):
                self.add(gid, ident + ": known AI voice upstream cannot be relabelled human or public domain", "FAIL")
            elif model_voice_inputs and origin not in ("script_synthesised", "ai_generated", "ai_assisted"):
                self.add(gid, ident + ": AI voice ancestry requires generation or deterministic creation provenance")
            creation = row.get("creation")
            narration_join = known_master or isinstance(creation, dict) and "narration" in creation
            if model_voice_inputs and isinstance(creation, dict) and not narration_join:
                # This adapter is for the existing Earth selection/master schemas;
                # generic voice processing keeps its existing provenance route.
                raw = self.bytes(gid, creation.get("receipt"), ident + " creation receipt")
                try:
                    receipt = json.loads(raw) if raw is not None else None
                except (ValueError, TypeError):
                    receipt = None
                narration_join = isinstance(receipt, dict) and receipt.get("schema") == "earth-stops.narration-master/1"
            if known_master and (not isinstance(creation, dict) or creation.get("receipt") != self.narration_master_ref):
                self.add(gid, ident + ": creation receipt differs from fixed narration master_assembly")
            if narration_join and (origin != "script_synthesised" or row.get("ai_generated") is not False or "generation" in row):
                self.add(gid, ident + ": joined model narration must bind deterministic creation, not human authorship or API generation", "FAIL")
            if origin == "script_synthesised" and not isinstance(row.get("generation"), dict):
                creation = row.get("creation")
                if not isinstance(creation, dict) or not _text(creation.get("tool")) or not _text(creation.get("tool_version")) or creation.get("upstream_dependencies") != ds:
                    self.add(gid, ident + ": derived/software creation tool/version/dependencies missing")
                else:
                    self.date(gid, creation.get("at"), ident + " creation")
                    self.ref(gid, creation.get("receipt"), ident + " actual creation receipt")
                    verification = creation.get("verification")
                    self.independent(verification, producer, ident + " creation verification", gid=gid)
                    expected = {key:indexed.get(key, {}).get("sha256") for key in ds}
                    if not isinstance(verification, dict) or verification.get("asset_sha256") != actual or verification.get("upstream_sha256") != expected or verification.get("tool_version") != creation.get("tool_version"):
                        self.add(gid, ident + ": creation approval not bound to output/tool/upstream bytes")
                    if narration_join:
                        self.narration_chain(row, creation, actual, ds, indexed, used)
            ai = row.get("ai_generated")
            if type(ai) is not bool:
                self.add(gid, ident + ": AI provenance not typed")
            self.ai_present = self.ai_present or ai is True
            if actual in self.required_ai_voice_sources:
                if ai is False or origin in ("human_authored", "public_domain"):
                    self.add("voice.licence", ident + ": known model narration falsely labelled human/non-AI", "FAIL")
                elif ai is not True or origin not in ("ai_generated", "ai_assisted"):
                    self.add("voice.licence", ident + ": known model narration requires typed AI origin")
            if actual in self.required_ai_sources:
                if ai is False or origin in ("human_authored", "public_domain"):
                    self.add(gid, ident + ": known AI script source is falsely labelled non-AI/human or public domain", "FAIL")
                elif ai is not True or origin not in ("ai_generated", "ai_assisted"):
                    self.add(gid, ident + ": known AI script source requires a matching AI origin")
            if (ai is False and origin in ("ai_generated", "ai_assisted")) or (ai is True and origin == "human_authored"):
                self.add(gid, ident + ": AI provenance contradicts declared origin", "FAIL")
            if ai is True or "generation" in row:
                gen = row.get("generation")
                if (ai is False and isinstance(gen, dict) and gen.get("model")
                        and origin in ("human_authored", "public_domain")):
                    self.add(gid, ident + ": model-generation provenance is falsely labelled non-AI/human or public domain", "FAIL")
                if not isinstance(gen, dict):
                    self.add(gid, ident + ": generation provenance missing")
                else:
                    for name in ("provider", "model", "version", "actual_plan"):
                        if not _text(gen.get(name)) or gen[name].strip().casefold() in ("unknown", "unverified", "latest", "main", "master", "default"):
                            self.add(gid, ident + ": generation " + name + " missing/unpinned")
                    generated = self.date(gid, gen.get("at"), ident + " generation date")
                    effective = _time(licence.get("effective_from")) if isinstance(licence, dict) else None
                    until = _time(licence.get("effective_until")) if isinstance(licence, dict) and "effective_until" in licence else None
                    authorization = reviews.get("commercial_authorization")
                    if not generated or not effective or effective > generated or (until is not None and generated > until) or not isinstance(authorization, dict) or authorization.get("generation_at") != gen.get("at"):
                        self.add(gid, ident + ": licence version/effective date not linked to actual generation")
                    ent = gen.get("entitlement")
                    self.decision(gid, ent, ident + " actual-plan entitlement", current_expiry=False)
                    if isinstance(ent, dict) and (ent.get("plan") != gen.get("actual_plan") or ent.get("provider") != gen.get("provider") or ent.get("model") != gen.get("model") or ent.get("version") != gen.get("version")):
                        self.add(gid, ident + ": entitlement not bound to actual provider/model/version/plan")
                    start = _time(ent.get("valid_from")) if isinstance(ent, dict) else None
                    end = _time(ent.get("valid_until")) if isinstance(ent, dict) else None
                    if not generated or not start or not end or not start <= generated <= end:
                        self.add(gid, ident + ": actual-plan entitlement does not cover the generation date")
                receipt_ref = row.get("generation_record")
                if self.ref(gid, receipt_ref, ident + " generation receipt"):
                    try:
                        receipt = json.loads(self.bytes(gid, receipt_ref, ident + " generation receipt bytes"))
                    except (ValueError, TypeError):
                        receipt = None
                    if (not isinstance(receipt, dict) or not isinstance(gen, dict)
                            or receipt.get("model") != gen.get("model")
                            or receipt.get("revision") != gen.get("version")
                            or receipt.get("output_sha256") != actual):
                        self.add(gid, ident + ": actual generation receipt does not bind model/version/output")
        for ident in ids:                                   # CR7-08: when a destination requests monetisation, every used row says so
            row = indexed.get(ident, {})
            note = row.get("monetisation")
            for platform in sorted(self.monetisation_requested):
                gate = KIND_GATE.get(row.get("kind"), "assets.rights")
                value = note.get(platform) if isinstance(note, dict) else None
                if value not in ("eligible_assessed", "not_requested", "not_eligible"):
                    self.add(gate, f"{ident}: a destination requests monetisation on {platform} but the asset carries no monetisation note for it")
                elif value != "eligible_assessed":
                    self.add(gate, f"{ident}: a destination requests monetisation on {platform} but the asset records it as {value}")
                else:
                    mev = note.get("evidence")
                    why, _ = evidence_refusals(self.reader, mev.get(platform) if isinstance(mev, dict) else mev, {
                        "decision": "monetisation", "platform": platform, "asset": ident, "asset_sha256": row.get("sha256"),
                        "platforms": [platform]})
                    for w in why:
                        self.add(gate, f"{ident}: monetisation for {platform} refused, {w}")
        used_hashes = {indexed[key].get("sha256") for key in ids if key in indexed and isinstance(indexed[key].get("sha256"), str)}
        if self.narration_master_sha is not None and self.narration_master_sha not in used_hashes:
            self.add("narration.verification", "fixed narration master is missing from the used-asset graph")
        if not self.required_sources.issubset(used_hashes):
            self.add("assets.rights", "exact script/book/translation sources are missing from the used-asset graph")
        for ident, ds in dependencies.items():
            if any(x not in ids for x in ds):
                self.add("assets.rights", ident + ": unlisted dependency")
        # Detect dependency cycles without recursion on untrusted graphs.
        remaining = {k: set(v) for k, v in dependencies.items()}
        while remaining:
            leaves = {k for k, v in remaining.items() if not v}
            if not leaves:
                self.add("assets.rights", "asset dependency cycle or unresolved dependency")
                break
            remaining = {k: v - leaves for k, v in remaining.items() if k not in leaves}
        roles = bom.get("role_assets")
        if not isinstance(roles, dict) or set(roles) != set(ROLES):
            self.add("assets.rights", "inventory does not map all six package roles")
        else:
            linked = set()
            for role in ROLES:
                values = roles[role]
                if not isinstance(values, list) or not values or any(not isinstance(x, str) or x not in ids for x in values):
                    self.add("assets.rights", role + ": inventory role links missing/invalid")
                else:
                    linked.update(values)
                    if not any(indexed.get(ident, {}).get("sha256") == hashes.get(role) for ident in values):
                        self.add("assets.rights", role + ": no ledger root binds the actual final component bytes")
            closure = set(linked)
            for _ in range(len(ids)):
                closure.update(x for key in tuple(closure) for x in dependencies.get(key, []))
            if closure != ids:
                self.add("assets.rights", "inventory includes assets disconnected from package roles")


def evaluate(reader, film_sha, active_regions, now=None):
    """Read-only gate contributions; malformed records become HOLD, never an exception.

    now is a timezone-aware UTC datetime or an ISO8601 UTC string. Reader's normal
    evidence bookkeeping (seen) is the only mutation; no source files are changed.
    """
    instant = datetime.now(timezone.utc) if now is None else _time(now) if isinstance(now, str) else now
    valid_now = isinstance(instant, datetime) and instant.tzinfo is not None and instant.utcoffset() == timedelta(0)
    c = _Check(reader, film_sha, active_regions, instant if valid_now else datetime.now(timezone.utc))
    try:
        if not valid_now:
            for gid in GATES:
                c.add(gid, "now must be an aware UTC instant")
        c.run()
    except Exception as exc:
        # Unexpected record shapes must not turn an earlier confirmed FAIL into HOLD.
        for gid in GATES:
            c.add(gid, "malformed publication evidence: " + type(exc).__name__)
    try:                                           # CR7-09: a not_a_destination Content ID entry is true only if it is not one
        for ident, platform in sorted(getattr(reader, "cid_not_destination", ()) or ()):
            if platform in (c.publication.get("platforms") or []):
                c.add("music.licence", f"{ident}: Content ID is recorded as not applicable on {platform}, which is a destination of this publication")
    except Exception:                              # noqa: BLE001
        pass
    deadline = min(c.deadlines).isoformat().replace("+00:00", "Z") if c.deadlines else None
    c.publication["valid_until"] = deadline
    seen = getattr(reader, "seen", {})
    evidence = {k: v for k, v in seen.items() if isinstance(k, str) and isinstance(v, str) and SHA.fullmatch(v)} if isinstance(seen, dict) else {}
    return {"gates": c.gates, "publication": c.publication, "evidence_sha256": dict(sorted(evidence.items())), "valid_until": deadline}
