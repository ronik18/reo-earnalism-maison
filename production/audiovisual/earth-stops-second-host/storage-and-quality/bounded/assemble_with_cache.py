"""Plug the verified cache into a continuous encoder without moving review gates."""
from contextlib import suppress
import hashlib
import json
import os
from pathlib import Path
import subprocess

from bounded_cache import AssemblyCache, CacheError, cache_workspace, forecast, sha_size


def pin_plan(path, digest):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise CacheError("Approval plan hash mismatch")
    return json.loads(raw)


def encode_plan(*, plan_path, plan_hash, sources, backend, validate_approval, decoder,
                encoder, verify_encoded, output, lease, output_reserve, temporary_reserve, prefetch=True):
    """Build one private candidate from sources selected by the approved plan.

    Adapters keep their existing authority, timing, review, mix and caption checks in
    validate_approval. It runs before downloads and again just before candidate commit.
    decoder streams one pinned input into the supplied sink. verify_encoded checks
    the complete candidate before it becomes visible. No upload or release action.
    The caller validates exact provider capacity and supplies a shared volume lease.
    """
    output = Path(output)
    plan = pin_plan(plan_path, plan_hash)
    validate_approval(plan)
    rows = plan["shots"]
    selected = [row["source"]["sha256"] for row in rows]
    if (len(rows) != len(sources) or selected != [source.sha256 for source in sources]
            or not all(row["state"] == "READY" and row["source"]["review"] == "ACCEPTED"
                       and row["source"]["form"] == "video" and not row["source"].get("raw_plate")
                       for row in rows)):
        raise CacheError("Frozen plan and accepted source pins differ")
    if output.exists():
        raise CacheError("Candidate output already exists")
    if Path(lease).parent.stat().st_dev != output.parent.stat().st_dev:
        raise CacheError("The lease and output must share a volume")
    capacity = forecast(sources, output=output_reserve, temporary=temporary_reserve, prefetch=prefetch)
    # Own this path even if another process creates output while this run is active.
    with cache_workspace(output.parent, lease, {"sha256": plan_hash, "sources": selected}) as work:
        part = work / ("candidate" + output.suffix)
        size = lambda: part.stat().st_size if part.exists() else 0
        cache = AssemblyCache(work, sources, backend, capacity, used_output=size)
        cache.guard(capacity.cache)
        process = None

        def receive(index, path):
            nonlocal process
            if process is None:
                process = subprocess.Popen(encoder(part), stdin=subprocess.PIPE)

            class Sink:
                def write(self, data):
                    cache.guard()
                    return process.stdin.write(data)

            decoder(rows[index], path, Sink())

        try:
            objects = cache.consume(receive, prefetch=prefetch)
            process.stdin.close()
            try:
                status = process.wait(timeout=180)
            except subprocess.TimeoutExpired:
                raise CacheError("Continuous encoder did not finalize within its bound") from None
            cache.guard()
            if status:
                raise CacheError("Continuous encoder failed")
            details = verify_encoded(part, plan)
            validate_approval(pin_plan(plan_path, plan_hash))
            digest, bytes_written = sha_size(part)
            with part.open("rb") as stream:
                os.fsync(stream.fileno())
            os.link(part, output)  # Same volume, commits atomically, refuses overwrite.
            return {"plan_sha256": plan_hash, "output_sha256": digest, "bytes": bytes_written,
                    "verified_objects": objects, "capacity_bytes": capacity.minimum_free, "output_checks": details}
        finally:
            if process is not None:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                if not process.stdin.closed:
                    with suppress(BrokenPipeError):
                        process.stdin.close()
