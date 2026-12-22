"""FV-1 cycle step for the existing private worker. Never starts a scheduler or publishes.

Use under the worker's exchange lock, after its authenticated Drive delta. The pinned
helper alone creates wire records. Only the existing owner-only relay can deliver them.
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "skills/earnalism-audiovisual/software"))
from eav import packaging as fv

check = fv._require_fv


def sha(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(file, pin=None):
    check(not file.is_symlink() and file.is_file(), "missing or indirect exchange file")
    raw = file.read_bytes()
    check(pin is None or hashlib.sha256(raw).hexdigest() == pin, "changed source")
    return json.loads(raw)


def save(path, previous, data):
    """Compare under a per-register lock. A stale worker may not erase newer findings."""
    fv.fv1_private_output(path, archive=True)
    check(not path.is_symlink() and path.parent.stat().st_mode & 0o077 == 0, "private register required")
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check((sha(path) if path.exists() else None) == previous, "stale register")
        payload = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n"
        if hashlib.sha256(payload).hexdigest() == previous:
            return
        if previous is not None:
            old = read(path, previous)
            fv.fv1_successor(old, data)
            history = path.parent / "history"
            history.mkdir(mode=0o700, exist_ok=True)
            check(not history.is_symlink() and history.stat().st_mode & 0o077 == 0, "unsafe archive")
            snapshot = history / previous
            if not snapshot.exists():
                with snapshot.open("xb") as fh:
                    fh.write(path.read_bytes())
                    fh.flush()
                    os.fsync(fh.fileno())
            check(not snapshot.is_symlink() and sha(snapshot) == previous, "changed predecessor")
            fd = os.open(history, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            data["previous_register_sha256"] = previous
            payload = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n"
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp.write(payload)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def stamp(now):
    return now.astimezone(dt.timezone.utc).isoformat()


def append(item, event, makers, next_action):
    """Apply a single validated event. Rejection leaves the original unchanged."""
    check(fv._fv_text(next_action), "next action required")
    updated = dict(item, status=event["state"], events=[*item["events"], event], next=next_action)
    fv.fv1_replay(updated, makers)
    item.update(updated)


def ingest(reg, source, pin, req, now):
    """Consume already authenticated findings as untrusted observations, never instructions."""
    field = "findings" if "findings" in source else "timecoded_findings"
    rid = source["id"]
    row = dict(kind="external", film=req["film"], revision=req["revision"], request_id=rid,
               review_sha256=pin, media_sha256=req["cut_sha256"], contract_sha256=req["contract_sha256"],
               request_sha256=source["request_sha256"], verdict=source["verdict"],
               finding_ids=[f"{rid}/{i+1}" for i in range(len(source[field]))])
    check(req["id"] == rid and source["contract_sha256"] == req["contract_sha256"]
          and source["cut_sha256"] == req["cut_sha256"] and source["media_id"] == req["media_id"],
          "unbound review")
    row["finding_count"] = len(row["finding_ids"])
    fv.fv1_external(row, source)
    new = []
    for n, (key, raw) in enumerate(zip(row["finding_ids"], source[field])):
        detail = raw if isinstance(raw, dict) else {}
        def value(name, fallback):
            return detail[name] if fv._fv_text(detail.get(name)) else fallback
        item = dict(id=key, film=row["film"], revision=row["revision"], review_sha256=pin,
                    locator=f"/{field}/{n}", timecode=value("timecode", "unlocated"), shot=value("shot", "unlocated"),
                    priority="P0", severity=value("severity", "untriaged"), impact=value("consequence", "untriaged"),
                    cause="untriaged", action=value("smallest_repair", "diagnose against primary evidence"),
                    owner="production", related=[], evidence={}, events=[])
        append(item, dict(state="OPEN", by="intake", at=stamp(now), proof_sha256=pin,
                          detail="New external observation, authority unchanged."), [], "Locate and triage before repair")
        new.append(item)
    reg["reviews"].append(row)
    reg["findings"].extend(new)
    fv.fv1_inventory(reg)
    return row


def queue(reg):
    """One independent next action per title. Never rerun a marked repeat or an unresolved hold."""
    fv.fv1_inventory(reg)
    result = {}
    for item in sorted(reg["findings"], key=lambda i: (i["priority"], i["status"] == "OPEN", i["id"])):
        if item["status"] in ("CLOSED", "BLOCKED", "RESUBMITTED") or item.get("duplicate_of"):
            continue
        result.setdefault(item["film"], {k: item[k] for k in ("id", "priority", "status", "next")})
    return result


def wire(root, helper_sha, run, *args):
    helper = root / "helper/fv1_exchange.py"
    check(fv._fv_digest(helper_sha) and not helper.is_symlink() and sha(helper) == helper_sha,
          "verify pinned exchange helper")
    result = subprocess.run([sys.executable, "-B", str(helper), "--inbox", str(root / "input"),
                             "--state", str(root / "state"), "--run", run, *args],
                            capture_output=True, timeout=20)
    check(result.returncode == 0, "helper refused or interrupted, reconcile before retry")
    return json.loads(result.stdout)


def reconcile(reg, root, helper_sha, run, now, stale_hours=24):
    """Read one owner-verified inbox delta. Underlying relay owns download, privacy checks and delivery."""
    box, state = root / "input", root / "state"
    data = read(state / "state.json")
    check(data["routing"] is True, "handshake required")
    rows = {r["request_id"]: r for r in reg["reviews"] if r["kind"] == "external"}
    check(len(rows) == sum(r["kind"] == "external" for r in reg["reviews"]), "duplicate review request")
    pending = []
    def wait(rid, why, file):
        age = now.timestamp() - file.stat().st_mtime
        pending.append(dict(request_id=rid, issue=why, stale=age > 3600 * stale_hours))
    known = set(rows) | set(data["requests"])
    for kind, folder in (("REVIEW", box), ("RECEIPT", box), ("REQUEST", state), ("ACK", state)):
        for p in folder.glob(kind + "-*.txt"):
            check(p.stem[len(kind)+1:] in known, "unknown exchange record, inspect privately")
    check(set(data["acks"]) <= known and set(data["receipts"]) <= set(data["acks"]), "orphan ACK or receipt")
    for rid in sorted(known):
        check(re.fullmatch(r"[a-zA-Z0-9_-]+", rid), "invalid request ID")
        req, row = None, rows.get(rid)
        if rid in data["requests"]:
            q = data["requests"][rid]
            path = state / f"REQUEST-{rid}.txt"
            req = read(path, q["sha256"])
            check(req["id"] == rid and req["task_id"] == reg["task_id"] and req["origin"] == "mac"
                  and req["film"] == q["film"] and req["media_id"] == q["media"]
                  and req["contract_sha256"] == q["contract"] and req["cut_sha256"] == q["cut"],
                  "incorrect request identity")
        src = box / f"REVIEW-{rid}.txt"
        if not src.exists():
            check(req and not row and rid not in data["acks"], "lost review")
            wait(rid, "confirm delivery or await response", path)
            continue
        pin = sha(src)
        review = read(src, pin)
        if not row:
            inspected = wire(root, helper_sha, run, "inspect", "--id", rid, "--cut", q["cut"],
                             "--contract", q["contract"])
            check(inspected["status"] in ("ADVISORY_ONLY", "SEEN") and review["request_sha256"] == q["sha256"],
                  "unmatched feedback")
            row = ingest(reg, review, pin, req, now)
            staged = reg.get("staged", {}).get(rid)
            if staged:
                check(staged["request_sha256"] == q["sha256"], "wrong staged request")
                row["av_sha256"] = staged["av_sha256"]
        check(row["review_sha256"] == pin, "review changed under existing ID")
        fv.fv1_external(row, review)
        if rid not in data["acks"]:
            check(not (box / f"RECEIPT-{rid}.txt").exists(), "receipt before ACK")
            wait(rid, "stage ACK after durable intake", src)
            continue
        a = data["acks"][rid]
        ack_path = state / f"ACK-{rid}.txt"
        ack = read(ack_path, a["sha256"])
        check(ack["task_id"] == reg["task_id"] and a["review_sha256"] == ack["review_sha256"] == pin,
              "ACK binding")
        if ack["status"] == "STALE":
            wait(rid, "archive stale response separately, never apply to current cut", ack_path)
            continue
        if rid not in data["receipts"]:
            wait(rid, "verify ACK delivery and consume receipt", ack_path)
            continue
        for key, digest in (("ack_sha256", a["sha256"]), ("receipt_sha256", data["receipts"][rid])):
            check(row.get(key, digest) == digest, "changed receipt chain")
            row[key] = digest
        receipt = read(box / f"RECEIPT-{rid}.txt", row["receipt_sha256"])
        fv.fv1_transport(row, review, req, ack, receipt)
        if rid in reg.get("staged", {}):
            batch = reg["staged"][rid]
            check(batch["request_sha256"] == row["request_sha256"] and batch["media_sha256"] == row["media_sha256"],
                  "wrong delivered revision")
            if not batch.get("matched_receipt"):
                for key in batch["ids"]:
                    item, = [i for i in reg["findings"] if i["id"] == key]
                    append(item, dict(state="RESUBMITTED", by="private relay", at=stamp(now),
                                      proof_sha256=row["receipt_sha256"], detail="Matched private return receipt only.",
                                      media_sha256=batch["media_sha256"], request_id=rid, private_verified=True,
                                      delivery_verified=True), [], "Obtain explicit independent disposition on this finding.")
                batch["matched_receipt"] = row["receipt_sha256"]
                reg["active"][row["film"]] = {k: batch[k] for k in ("media_sha256", "av_sha256", "contract_sha256")}
    reg["pending"] = pending
    reg["next_by_title"] = queue(reg)
    return pending


def advance(reg, root, helper_sha, run):
    """After durable intake, advance at most one wire action. Never retry an uncertain upload."""
    if not reg["pending"]:
        return "IDLE"
    issue = reg["pending"][0]
    rid = issue["request_id"]
    if issue["stale"]:
        return "INSPECT_STALE"
    if issue["issue"] == "stage ACK after durable intake":
        row, = [r for r in reg["reviews"] if r["kind"] == "external" and r["request_id"] == rid]
        active = reg.get("staged", {}).get(rid) or reg["active"][row["film"]]
        current = (active["media_sha256"], active["contract_sha256"])
        status = "STALE" if current != (row["media_sha256"], row["contract_sha256"]) else (
            "RECEIVED" if row["verdict"] == "READY_FOR_INDEPENDENT_REVIEW" else "HELD")
        output = wire(root, helper_sha, run, "ack", "--id", rid, "--cut", current[0],
                      "--contract", current[1], "--status", status)
        check(output["status"] in ("STAGED_LOCAL", "REUSE"), "ACK uncertain")
        return "VERIFY_ACK_DELIVERY"
    if issue["issue"] == "verify ACK delivery and consume receipt":
        if (root / "input" / f"RECEIPT-{rid}.txt").is_file():
            result = wire(root, helper_sha, run, "receipt", "--id", rid)
            check(result["status"] in ("SEEN", "RECEIPT_MATCHED_ROUTING_ONLY"), "receipt uncertain")
            return "RECONCILE_RECEIPT"
    return "VERIFY_RELAY_OR_WAIT"


def av_pin(media):
    """Fingerprint picture, sound and decoded timed text, ignoring container-only edits."""
    result = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-protocol_whitelist", "file",
                             "-i", str(media), "-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
                             "-f", "streamhash", "-hash", "sha256", "pipe:1"],
                            timeout=900, capture_output=True, check=True)
    lines = result.stdout.decode("ascii").splitlines()
    check(len(lines) == 2 and all(re.fullmatch(str(i) + "," + kind + r",SHA256=[0-9a-f]{64}", lines[i])
                                  for i, kind in enumerate(("v", "a"))), "missing media stream")
    tracks = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams", "s",
                             "-show_entries", "stream=index", "-of", "csv=p=0", str(media)],
                            capture_output=True, timeout=60, check=True)
    if not tracks.stdout.strip():
        return hashlib.sha256(result.stdout).hexdigest()  # burned text is part of the picture
    check(len(tracks.stdout.splitlines()) == 1, "verify all caption tracks separately")
    captions = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-protocol_whitelist", "file",
                               "-i", str(media), "-map", "0:s:0", "-f", "srt", "pipe:1"],
                              capture_output=True, timeout=300, check=True)
    check(captions.stdout.strip(), "no decoded selectable captions")
    return hashlib.sha256(result.stdout + b"\x00" + captions.stdout).hexdigest()


def bind_reviewed(reg, root, rid, media):
    """Restore a packet fingerprint from exact previously reviewed bytes. Never select a cut."""
    check(re.fullmatch(r"[a-zA-Z0-9_-]+", rid), "invalid request ID")
    rows = [r for r in fv.fv1_inventory(reg).values() if r["kind"] == "external" and r["request_id"] == rid]
    check(len(rows) == 1, "unknown or duplicate review")
    row = rows[0]
    state, box = root / "state", root / "input"
    ledger = read(state / "state.json")
    receipt = row.get("receipt_sha256")
    check(ledger["routing"] is True and fv._fv_digest(receipt) and ledger["receipts"].get(rid) == receipt
          and fv._fv_digest(row.get("ack_sha256"))
          and ledger["acks"].get(rid, {}).get("sha256") == row["ack_sha256"], "missing delivery chain")
    review = read(box / f"REVIEW-{rid}.txt", row["review_sha256"])
    ack = read(state / f"ACK-{rid}.txt", row["ack_sha256"])
    check(ack["task_id"] == reg["task_id"], "wrong review task")
    request = None
    if rid in ledger["requests"]:
        pin = row.get("request_sha256")
        check(fv._fv_digest(pin) and ledger["requests"][rid]["sha256"] == pin, "wrong request")
        request = read(state / f"REQUEST-{rid}.txt", pin)
    fv.fv1_transport(row, review, request, ack, read(box / f"RECEIPT-{rid}.txt", receipt))
    check(media.is_file() and media.absolute() == media.resolve() and media.stat().st_size > 0
          and sha(media) == row["media_sha256"], "wrong reviewed export")
    targets = [row]
    active = reg["active"].get(row["film"])
    if active and active["media_sha256"] == row["media_sha256"]:
        check(request and active["contract_sha256"] == row["contract_sha256"],
              "active cut requires the original bound request")
        targets.append(active)
    pin = av_pin(media)
    check(fv._fv_digest(pin) and sha(media) == row["media_sha256"]
          and all(t.get("av_sha256", pin) == pin for t in targets), "changed media or fingerprint")
    for target in targets:
        target.setdefault("av_sha256", pin)
    return pin


def stage(reg, root, helper_sha, run, admission, media, proof_pin):
    """Stage one new request through fv1-review/1. Returns a local receipt only, never a delivery."""
    check(not reg["pending"], "one pending item per review run")
    check(not media.is_symlink() and media.is_file() and media.stat().st_size > 0, "missing media")
    check(fv._fv_digest(proof_pin), "pinned private preflight required")
    proof = read(admission, proof_pin)
    cut = sha(media)
    check(fv._fv_digest(proof.get("source_provenance_sha256"))
          and fv._fv_text(proof.get("coverage")) and fv._fv_text(proof.get("limitations")),
          "missing source, coverage or limitations")
    sources = read(admission.parent / proof["source_provenance_sha256"], proof["source_provenance_sha256"])
    check(sources.get("schema") == "eav.fv1-sources/1" and sources.get("film_sha256") == cut
          and sources.get("contract_sha256") == proof["contract_sha256"]
          and isinstance(sources.get("sources"), list) and sources["sources"], "wrong source manifest")
    for source in sources["sources"]:
        ref = source["sha256"]
        check(fv._fv_text(source["role"]) and fv._fv_text(source["origin"]) and fv._fv_digest(ref)
              and not (admission.parent / ref).is_symlink() and sha(admission.parent / ref) == ref,
              "missing source bytes")
    check(proof["media_sha256"] == cut and proof["previous_sha256"] != cut
          and all(proof.get(k) is True for k in ("private_owner_only", "verified_upload", "technical_pass",
                 "timing_preserved", "captions_checked", "audio_preserved", "integrity_pass", "material_change")),
          "missing technical, privacy or material evidence")
    check(all(fv._fv_digest(proof[k]) for k in ("previous_sha256", "contract_sha256", "av_sha256",
                                                "previous_av_sha256", "upload_receipt_sha256"))
          and proof["av_sha256"] != proof["previous_av_sha256"], "packaging-only revision")
    earlier = [r for r in reg["reviews"] if r["kind"] == "external" and r["film"] == proof["film"]]
    check(not any(r["media_sha256"] == cut or r["revision"] == proof["revision"] for r in earlier),
          "duplicate revision")
    # Catch a second child before any wire side effect, including after a cleared pending flag.
    parents = fv._fv1_parents(dict(lineage=reg.get("lineage", [])))
    parent = proof["previous_sha256"]
    check(parents.get(cut, parent) == parent
          and not any(p == parent and child != cut for child, p in parents.items())
          and not fv._fv1_descends(parents, parent, cut)
          and not any(x.get("parent_sha256") == parent or x["media_sha256"] == cut
                      for x in reg.get("staged", {}).values()), "already staged child or forked cut")
    active = reg["active"].get(proof["film"])
    check(active and active["media_sha256"] == proof["previous_sha256"]
          and active["contract_sha256"] == proof["contract_sha256"], "stale active baseline")
    check(all(r.get("av_sha256", active.get("av_sha256")) == active.get("av_sha256")
              for r in earlier if r["media_sha256"] == proof["previous_sha256"]),
          "active fingerprint conflicts with review history")
    check(active.get("av_sha256") == proof["previous_av_sha256"] and av_pin(media) == proof["av_sha256"]
          and sha(media) == cut, "unverified stream fingerprint or changed media")
    check(not earlier or any(r["media_sha256"] == proof["previous_sha256"]
                             and r["contract_sha256"] == proof["contract_sha256"] for r in earlier),
          "unknown baseline or changed contract")
    check(not any(i.get("av_sha256") == proof["av_sha256"] for i in earlier), "repeat content")
    fixes = [i for i in reg["findings"] if i["id"] in proof["ids"]]
    check(fixes and len(fixes) == len(proof["ids"]), "no matched fixes")
    for item in fixes:
        check(item["film"] == proof["film"] and fv.fv1_replay(item, []) == "REGRESSION_PASSED"
              and item["events"][-1]["media_sha256"] == cut, "untested correction")
    data = read(root / "state/state.json")
    check(data["routing"] is True and set(data["requests"]) <= set(data["receipts"])
          and not any(v["cut"] == cut for v in data["requests"].values()), "outstanding or duplicate submission")
    result = wire(root, helper_sha, run, "request", "--film", proof["film"], "--revision", proof["revision"],
                  "--cut", cut, "--contract", proof["contract_sha256"], "--format", proof["format"],
                  "--media", proof["media_id"])
    check(result["status"] == "STAGED_LOCAL", "reconcile existing request")
    req = result["file"]
    saved = read(root / "state" / ("REQUEST-" + req["id"] + ".txt"), req["sha256"])
    check(saved["id"] == req["id"] and saved["type"] == "request" and saved["schema"] == "fv1-review/1"
          and saved["origin"] == "mac" and saved["task_id"] == reg["task_id"] and saved["cut_sha256"] == cut and saved["run_id"] == run
          and all(saved[k] == proof[k] for k in ("film", "revision", "media_id", "format", "contract_sha256")),
          "staged request binding")
    reg.setdefault("staged", {})[req["id"]] = {
        "parent_sha256": proof["previous_sha256"],
        "ids": proof["ids"], "proof_sha256": proof_pin, "request_sha256": req["sha256"],
        "source_provenance_sha256": proof["source_provenance_sha256"], "coverage": proof["coverage"],
        "limitations": proof["limitations"],
        "media_sha256": cut, "av_sha256": proof["av_sha256"], "contract_sha256": proof["contract_sha256"]}
    reg["pending"] = [dict(request_id=req["id"], issue="verify owner-only relay delivery", stale=False)]
    return req["sha256"]



def correction_index(reg):
    """Derive reviewer worksheet fields from immutable sources, including every older cut."""
    reviews = fv.fv1_inventory(reg)
    parents = fv._fv1_parents(reg)
    cuts = {r["media_sha256"] for r in reviews.values()} | set(parents) | set(parents.values())
    return dict(review_sha256s=sorted(reviews),
                index={k: r["finding_ids"] for k, r in reviews.items()},
                classes={i["id"]: fv.fv1_classes(i, reviews[i["review_sha256"]]["media_sha256"], cuts)
                         for i in reg["findings"]})


def apply_evidence(reader, reg, digest, change):
    """One already authenticated, title-specific return. No authoring signatures or receipt events."""
    from eav import prove
    from copy import deepcopy
    check(change["schema"] == "eav.fv1-evidence-batch/1" and change["register_sha256"] == digest
          and change["task_id"] == reg["task_id"] and change["title_id"] == reader.title_id == reg["title_id"]
          and isinstance(change["records"], list) and change["records"], "stale or unbound change")
    result = deepcopy(reg)
    reviews = fv.fv1_inventory(result)
    check(reviews and len({r["film"] for r in reviews.values()}) == 1, "project the reviewed title before writing")
    items = {i["id"]: i for i in result["findings"]}
    requests = [r for r in reviews.values() if r["kind"] == "external"]
    returns = {r["request_id"]: r for r in requests}
    check(len(returns) == len(requests), "duplicate return")
    makers = [reader.producer, *reg.get("makers", []), *(v["by"] for v in prove.versions(reader.root))]
    makers += [e["by"] for i in items.values() for e in i["events"] if e["state"] in ("IN_PROGRESS", "FIX_IMPLEMENTED")]
    makers += [op["record"]["by"] for op in change["records"] if op["kind"] in ("IN_PROGRESS", "FIX_IMPLEMENTED")]
    check(all(fv._fv_person(m) for m in makers), "missing maker")
    owner = fv._fv_signer(change["by"])
    check(owner and owner not in {fv._fv_person(m) for m in makers}, "independent handoff required")
    fv._fv1_chain(reader, result)
    for review in reviews.values():
        review.setdefault("finding_count", len(review["finding_ids"]))
    result.setdefault("lineage", [])
    completed = set()
    for op in change["records"]:
        k, row = op["kind"], op["record"]
        check(fv._fv_digest(row["proof_sha256"]), "missing evidence")
        if k == "LINEAGE":
            check(op.get("finding") is None and set(row) == {"parent_sha256", "media_sha256", "proof_sha256"},
                  "malformed lineage")
            parents = fv._fv1_parents(result)
            known = {r["media_sha256"] for r in reviews.values()} | set(parents) | set(parents.values())
            check(not any((s.get("parent_sha256") == row["parent_sha256"] or s["media_sha256"] == row["media_sha256"])
                          and (s.get("parent_sha256"), s["media_sha256"]) != (row["parent_sha256"], row["media_sha256"])
                          for s in result.get("staged", {}).values()), "disagrees with staged revision")
            check(row["parent_sha256"] in known, "unseen predecessor")
            check(not any(r["media_sha256"] == row["media_sha256"] for r in reviews.values()),
                  "cannot reparent a previously reviewed cut")
            fv._fv1_proof(reader, k, row)
            result["lineage"].append(row)
            fv._fv1_parents(result)
            continue
        item = items[op["finding"]]
        check(k == row["state"] and k not in ("OPEN", "RESUBMITTED"), "intake and receipt belong to relay")
        fv._fv1_proof(reader, k, row, item["id"])
        parents = fv._fv1_parents(result)
        origin = reviews[item["review_sha256"]]["media_sha256"]
        if k in ("RETEST", "FIX_IMPLEMENTED"):
            check(parents.get(row["media_sha256"]) == row["before_sha256"]
                  and fv._fv1_descends(parents, row["before_sha256"], origin), "missing direct before/after edge")
        if k in ("NO_DEFECT", "INDEPENDENTLY_VERIFIED", "CLOSED"):
            check(not result["pending"] and fv._fv_signer(row["by"]) == owner, "missing independent sign-off")
            ret = returns.get(row["request_id"])
            evidence = item["events"][-1] if k == "CLOSED" else row
            check(ret and ret["media_sha256"] == row["media_sha256"]
                  and fv._fv1_descends(parents, row["media_sha256"], origin)
                  and ret["contract_sha256"] == change["contract_sha256"]
                  and ret["review_sha256"] == evidence.get("response_sha256")
                  and row.get("response_sha256", ret["review_sha256"]) == ret["review_sha256"]
                  and ret["verdict"] == "READY_FOR_INDEPENDENT_REVIEW", "unverified returned cut")
            completed.add(row["request_id"])
        append(item, row, makers, op["next"])
    check(change["contract_sha256"] == prove.contract_sha256(prove.governing(reader.root)), "stale contract")
    for rid in completed or [None]:
        fv._fv1_sources(reader, result, rid, makers)
    parents = fv._fv1_parents(result)
    for item in items.values():
        fv.fv1_replay(item, makers)
        fv._fv1_closed_cuts(item, reviews[item["review_sha256"]]["media_sha256"],
                            parents, returns, change["contract_sha256"])
    fv.fv1_successor(reg, result)
    result["next_by_title"] = queue(result)
    return result


def evidence_command(argv):
    """Offline only. Supply the immutable pin obtained separately from the integration owner."""
    from eav import releasegate
    p = argparse.ArgumentParser(description=evidence_command.__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--packet", type=Path, required=True)
    p.add_argument("--proof-pin", required=True)
    args = p.parse_args(argv)
    check(fv._fv_digest(args.proof_pin), "reviewed digest required")
    change = read(args.packet, args.proof_pin)
    root = args.root.absolute()
    path = root / fv.FV1_REGISTER
    check(root == root.resolve() and path == path.resolve() and path.parent.stat().st_mode & 0o077 == 0,
          "use an isolated private title")
    fv.fv1_private_output(path)
    reader = releasegate._Reader(root, None)
    check(reader.note("rights/assets.json"), "missing producer")
    rights = read(reader.path("rights/assets.json"), reader.seen["rights/assets.json"])
    reader.title_id, reader.producer = rights["title"], rights["producer"]
    check(fv._fv_text(reader.title_id) and fv._fv_person(reader.producer), "missing producer identity")
    old = sha(path)
    reg = read(path, old)
    updated = apply_evidence(reader, reg, old, change)
    view = correction_index(updated)
    reader.stable()
    save(path, old, updated)
    check(read(path) == updated, "register advanced again, refresh before handoff")
    return dict(register_sha256=sha(path), worksheet=view)


def dispatch_request(action, payload):
    """An unsigned request for the established independent authority. Never output private payloads."""
    check(action in ("build", "stage", "provider", "resume", "scene", "assemble", "section_s_start"),
          "unknown dispatch action")
    key = fv.fv1_action_sha256(action, payload)
    return dict(action=action, action_sha256=key, authorized=False, destination=f"prove/fv1/dispatch/{key}.json")


def install_dispatch(reader, action, payload, packet, pin):
    """Install the independently issued, pinned document once. Never mint or consume authority here."""
    from eav import prove, releasegate
    check(fv._fv_digest(pin), "missing reviewed authority hash")
    auth = read(packet, pin)
    req = dispatch_request(action, payload)
    rel = req["destination"]
    fv.fv1_private_output(reader.root / rel)
    check(auth["schema"] == "eav.fv1-dispatch/1" and auth["authorized"] is True, "unsigned dispatch request")
    if auth.get("scope") == "PRIVATE_PROOF":
        fv._fv_initial(reader, auth, action, payload, consume=False)
    else:
        check(reader.note("rights/assets.json"), "missing producer")
        rights = read(reader.path("rights/assets.json"), reader.seen["rights/assets.json"])
        reader.title_id, reader.producer = rights["title"], rights["producer"]
        check(fv._fv_text(reader.title_id) and fv._fv_person(reader.producer), "missing producer identity")
        versions = prove.versions(reader.root)
        check(versions, "initial admission must be reviewed separately")
        version = versions[-1]
        fv._fv1_check_dispatch(reader, version["film_sha256"], version["contract_sha256"], req["action_sha256"],
                               action=action, payload=payload, auth=auth)
    data = packet.read_bytes()
    check(hashlib.sha256(data).hexdigest() == pin, "decision changed")
    reader.stable()
    releasegate._write_once(reader.root, rel, data)
    return dict(action_sha256=req["action_sha256"], installed_sha256=pin)


def dispatch_command(argv):
    from eav import releasegate
    p = argparse.ArgumentParser(description=dispatch_request.__doc__)
    p.add_argument("--action", required=True)
    p.add_argument("--payload", type=Path, required=True)
    p.add_argument("--root", type=Path)
    p.add_argument("--authority", type=Path)
    p.add_argument("--proof-pin")
    args = p.parse_args(argv)
    payload = read(args.payload)
    if args.root and not args.authority and not args.proof_pin:
        check(args.action == "build" and args.root.absolute() == args.root.resolve(), "named proof build required")
        reader = releasegate._Reader(args.root, None)
        preview = fv.fv1_initial_request(reader, payload)
        reader.stable()
        return dict(preview, authorized=False, scope="PRIVATE_PROOF",
                    destination=dispatch_request(args.action, payload)["destination"])
    if not any((args.root, args.authority, args.proof_pin)):
        return dispatch_request(args.action, payload)
    check(all((args.root, args.authority, args.proof_pin)), "incomplete independent authority")
    check(args.root.absolute() == args.root.resolve(), "indirect private title")
    reader = releasegate._Reader(args.root, None)
    return install_dispatch(reader, args.action, payload, args.authority, args.proof_pin)


def main():
    if sys.argv[1:2] in (["evidence"], ["dispatch"]):
        os.umask(0o077)
        command = evidence_command if sys.argv[1] == "evidence" else dispatch_command
        print(json.dumps(command(sys.argv[2:]), ensure_ascii=False, sort_keys=True))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("register", "exchange"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("helper-sha", "run"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--advance", action="store_true")
    parser.add_argument("--admission", type=Path)
    parser.add_argument("--proof-pin")
    parser.add_argument("--media", type=Path)
    parser.add_argument("--bind-reviewed", metavar="REQUEST_ID")
    args = parser.parse_args()
    os.umask(0o077)
    fv.fv1_private_output(args.register, archive=True)
    old = sha(args.register)
    reg = read(args.register, old)
    if args.bind_reviewed is not None:
        check(args.media and not args.advance and args.admission is None and args.proof_pin is None,
              "bind a reviewed export separately from staging and delivery")
        pin = bind_reviewed(reg, args.exchange, args.bind_reviewed, args.media)
        save(args.register, old, reg)
        check(read(args.register) == reg, "register advanced during binding")
        print(json.dumps(dict(request_id=args.bind_reviewed, av_sha256=pin, register_sha256=sha(args.register))))
        return
    reconcile(reg, args.exchange, args.helper_sha, args.run, dt.datetime.now(dt.timezone.utc))
    save(args.register, old, reg)
    if args.advance and reg["pending"]:
        old = sha(args.register)
        check(read(args.register, old) == reg, "register changed before wire action")
        print(advance(reg, args.exchange, args.helper_sha, args.run))
        reconcile(reg, args.exchange, args.helper_sha, args.run, dt.datetime.now(dt.timezone.utc))
        save(args.register, old, reg)
    elif args.admission:
        old = sha(args.register)
        check(read(args.register, old) == reg, "register changed before submission")
        req = stage(reg, args.exchange, args.helper_sha, args.run, args.admission, args.media, args.proof_pin)
        save(args.register, old, reg)
        print("STAGED_LOCAL", req)
    print(json.dumps(dict(rows=len(reg["findings"]), pending=len(reg["pending"]),
                          queues={k: v["id"] for k, v in reg["next_by_title"].items()})))


if __name__ == "__main__":
    main()
