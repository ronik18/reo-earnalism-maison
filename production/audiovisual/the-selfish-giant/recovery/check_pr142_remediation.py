#!/usr/bin/env python3
"""Check PR142's committed metadata correction; never accesses media or providers.

Run from any directory with Python 3.9+ and Git. The explicit historical Git
objects must be present locally. A PASS is neither media nor release acceptance.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys


BASE = "b3a61bc4e1c17ab08f89ff411fa97adac39b5a6a"
SOURCE = "a0ae406b471cc9a36df05ecc3b65de90b45b7c41"
RERUN_CODE = "973f765f071bb667b17ae35cd371f6356ef36229"
THAKURDA = "production/audiovisual/thakurda/"
GIANT = "production/audiovisual/the-selfish-giant/"


class CheckFailure(Exception):
    pass


def require(ok, message):
    if not ok:
        raise CheckFailure(message)


def repository():
    for parent in Path(__file__).resolve().parents:
        if (parent / ".git").exists():
            return parent
    raise CheckFailure("Run this file inside the Maison Git checkout; .git was not found.")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(root):
    def raw(path):
        return (root / path).read_bytes()

    def load(path):
        return json.loads(raw(path))

    def historical(ref, path):
        try:
            result = subprocess.run(
                ["git", "--no-lazy-fetch", "show", ref + ":" + path], cwd=root,
                env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), timeout=15,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
        except subprocess.TimeoutExpired:
            raise CheckFailure(
                "Offline Git read exceeded 15s for {}:{}; check local object/storage availability "
                "before retrying. No network fallback is permitted.".format(ref, path)
            )
        require(result.returncode == 0,
                "Offline Git read refused or local object missing for {}:{}. Ensure Git supports "
                "--no-lazy-fetch and obtain required objects separately before checking; "
                "there is no network fallback.".format(ref, path))
        return result.stdout

    correction_path = THAKURDA + "review/revalidation-provenance-correction-20261218.json"
    original_path = THAKURDA + "review/revalidation-20261217.json"
    correction = load(correction_path)
    original = load(original_path)
    provenance = correction["provenance_correction"]
    require(correction["code_commit"] == RERUN_CODE
            and provenance["rerun_code_commit"] == RERUN_CODE
            and provenance["before_commit"] == BASE
            and provenance["reviewed_head"] == SOURCE,
            "Corrected manifest must name the explicit base, delivered source and rerun-code commits.")
    require(correction["supersedes_provenance_only_of"] == "review/revalidation-20261217.json",
            "Corrected manifest no longer explicitly supersedes the old provenance.")
    require(raw(original_path) == historical(SOURCE, original_path)
            and digest(raw(original_path)) == correction["original_revalidation_sha256"],
            "Original revalidation bytes/hash changed; preserve that historical evidence.")
    jobs = correction["jobs"]
    require(len(jobs) == 17 and len({row["job"] for row in jobs}) == 17,
            "Expected 17 distinct historical jobs in the correction manifest.")
    original_jobs = {row["job"]: row for row in original["jobs"]}
    changed_bindings = []
    rerun_jobs = {}
    for row in jobs:
        job = row["job"]
        path = THAKURDA + "review/import-check-" + job + ".json"
        before, current = historical(BASE, path), raw(path)
        require(current == historical(SOURCE, path), "Import report was changed: " + path)
        require(row["before_sha256"] == digest(before)
                and row["old_version"] == json.loads(before)["check_version"],
                "False before hash/version for " + job)
        if row["status"] == "BLOCKED":
            require(job == "edit-thakurda-reffix-release-injob-20261216" and before == current,
                    "Unexpected blocked/rewritten historical report: " + job)
        else:
            require(row["status"] == "REVALIDATED" and row["after_sha256"] == digest(current)
                    and row["check_version"] == json.loads(current)["check_version"] == 3,
                    "Wrong current hash/version/status for " + job)
            rerun_jobs[job] = row
        if "v2-f01s008" in job:
            old = original_jobs[job]
            require(row["old_version"] == 2 and old["old_version"] == 3
                    and old["before_sha256"] == row["after_sha256"]
                    and old["before_sha256"] != row["before_sha256"],
                    "The prior v2 false-before error is not explicitly corrected: " + job)
            changed_bindings.append(job)
    require(len(rerun_jobs) == 16 and len(changed_bindings) == 9,
            "Expected 16 real reruns and nine corrected v2 before-bindings.")

    decisions = THAKURDA + "decisions.jsonl"
    require(raw(decisions).startswith(historical(SOURCE, decisions)),
            "Historical Thakurda decisions were not preserved append-only.")
    matching = [json.loads(line) for line in raw(decisions).splitlines()
                if line.strip()]
    matching = [row for row in matching if row.get("kind") == "evidence_correction"
                and row.get("code_commit") == RERUN_CODE and row.get("before_commit") == BASE]
    require(len(matching) == 1, "Expected one transparent rerun provenance-correction decision.")
    decision = matching[0]
    require(decision["reviewed_head"] == SOURCE and len(decision["bindings"]) == 16
            and {row["job"] for row in decision["corrections"]} == set(changed_bindings),
            "Decision must bind all 16 reruns and the nine corrected jobs.")
    require(len(decision["corrections"]) == 9, "Duplicate/missing correction decision rows.")
    for row in decision["bindings"]:
        expected = rerun_jobs[row["job"]]
        require(row["path"] == THAKURDA + "review/import-check-" + row["job"] + ".json"
                and all(row[key] == expected[key] for key in
                        ("before_sha256", "after_sha256", "old_version", "check_version")),
                "Decision hash/version binding differs for " + row["job"])
    require({row["job"] for row in decision["bindings"]} == set(rerun_jobs),
            "Decision repeats or omits a rerun binding.")
    for row in decision["corrections"]:
        old, corrected = original_jobs[row["job"]], rerun_jobs[row["job"]]
        require(row["previously_recorded_before_sha256"] == old["before_sha256"]
                and row["previously_recorded_old_version"] == old["old_version"]
                and row["correct_before_sha256"] == corrected["before_sha256"]
                and row["correct_old_version"] == corrected["old_version"],
                "Transparent previous/corrected values differ for " + row["job"])
    proposal = raw(THAKURDA + "specs/v2-f01s008/controlled-proof-20261217.md").decode()
    require("review/revalidation-provenance-correction-20261218.json" in proposal
            and digest(raw(correction_path)) in proposal,
            "Current Thakurda proposal lacks the corrected provenance filename/hash pin.")

    old_matrix_path = GIANT + "recovery/remediation-matrix-20261217.csv"
    new_matrix_path = GIANT + "recovery/remediation-matrix-20261218.csv"
    require(raw(old_matrix_path) == historical(SOURCE, old_matrix_path),
            "Historical recovery matrix changed.")
    old_rows = list(csv.DictReader(io.StringIO(raw(old_matrix_path).decode())))
    rows = list(csv.DictReader(io.StringIO(raw(new_matrix_path).decode())))
    require(len(rows) == len(old_rows) == 62 and len({row["key"] for row in rows}) == 62,
            "Expected 62 distinct recovery matrix slots.")
    current = {row["key"]: row for row in rows}
    for old in old_rows:
        row = current[old["key"]]
        require(all(row[key] == value for key, value in old.items()),
                "Historical matrix column changed for " + old["key"])
    native = load(GIANT + "recovery/unheld-native-review-20261217.json")["rows"]
    require(len(native) == 38 and len({row["key"] for row in native}) == 38,
            "Expected 38 distinct unheld native still-review records.")
    for observation in native:
        row = current[observation["key"]]
        require(row["native_review_state"] == observation["verdict"]
                and row["recorded_sha256"] == observation["sha256"]
                and row["native_review_action"] == observation["action"],
                "Current matrix does not preserve exact native evidence for " + row["key"])
        restricted = observation["verdict"] != "CONDITIONAL_STILL_REUSE"
        require(row["acceptance_state"] == ("HOLD" if restricted else
                "CONDITIONAL_STILL_ONLY_RECIPROCAL_REVIEW_PENDING"),
                "Restricted/conditional production state changed for " + row["key"])
    require(sum(row["historical_hold"] == "True" for row in rows) == 22
            and all(row["acceptance_state"] == "HOLD" for row in rows
                    if row["historical_hold"] == "True"), "Historical 22 holds changed.")
    require(sum(row["native_review_state"].startswith("HOLD") for row in rows) == 23,
            "Expected 23 literal new HOLD verdicts, not 24.")
    require([row["key"] for row in rows if row["native_review_state"] ==
             "CONDITIONAL_POSE_REFERENCE_ONLY"] == ["f01s009-1"],
            "Expected f01s009-1 as the sole pose-only restricted input.")
    require(sum(row["acceptance_state"] == "CONDITIONAL_STILL_ONLY_RECIPROCAL_REVIEW_PENDING"
                for row in rows) == 14, "Expected 14 conditional still-only inputs.")
    require({row["key"] for row in rows if row["native_review_state"].startswith("ORIGINAL_MISSING")}
            == {"f01s002-1", "f01s008-2"}, "Missing-original slot identities changed.")

    contract_path = GIANT + "prove/contract-v1.json"
    estimate_path = GIANT + "recovery/resource-estimate-20261217.json"
    contract, estimate = load(contract_path), load(estimate_path)
    proof = load(GIANT + "prove/proof-f01s010-4-draft.json")
    require(contract["frozen"] is None and proof["frozen"] is None,
            "A draft was frozen; this correction does not authorise acceptance.")
    require(contract["budget"] == json.loads(historical(SOURCE, contract_path))["budget"]
            and all(contract["budget"][key] == 0 for key in
                    ("colab_cu_max", "modal_usd_max", "hosted_credits_max", "wall_hours_max")),
            "Full-film draft allocations changed from the zero historical draft.")
    dispositions = load(GIANT + "recovery/contract-revision-20261217.json")["dispositions"]
    require(dispositions["LC-02"].startswith("REOPENED")
            and dispositions["LC-03"].startswith("OPEN"), "LC-02/LC-03 must remain honestly open.")
    for path in (contract_path, old_matrix_path, new_matrix_path):
        require(estimate["input_sha256"][path] == digest(raw(path)),
                "Current estimate has stale input hash: " + path)
    for path, prefix in ((contract_path, "PIN parent.prove.contract-v1.json SHA256 "),
                         (estimate_path, "PIN recovery.resource-estimate-20261217.json SHA256 ")):
        require(prefix + digest(raw(path)) in proof["notes"], "Proof has stale pin: " + path)
    require(estimate["financial_changes"] is False and estimate["provider_calls"] == 0
            and estimate["GPU_jobs"] == 0, "Metadata correction must not claim a dispatch/allocation.")
    print("PASS PR142 metadata: 16 before/current pairs; 9 corrections; 62 preserved rows; "
          "22 historical + 23 HOLD + 1 pose-only / 14 conditional / 2 missing; "
          "proposal pins current; LC-02/03 OPEN, drafts UNFROZEN, full-film allocations zero. "
          "No media/release acceptance.")


if __name__ == "__main__":
    try:
        check(repository())
    except (CheckFailure, OSError, ValueError, KeyError, TypeError) as error:
        print("FAIL PR142 metadata: " + str(error), file=sys.stderr)
        sys.exit(1)
