"""Bind the original production records to the exact media object before handoff."""
import json
from pathlib import Path

from bounded_cache import CacheError, decode_manifest, sha_size


def bind_records(*, media_name, media_sha256, media_size, storage_manifest, maker_manifest,
                 frame_records, validate_maker):
    """Require all three original records and title-specific format validation.

    validate_maker reads the original maker and frame records and verifies their
    binding to the supplied media SHA-256. A separately authorized derived revision
    has its own maker records and a separate identity.
    """
    files = {"storage_manifest": Path(storage_manifest), "maker_manifest": Path(maker_manifest),
             "frame_records": Path(frame_records)}
    if len({path.resolve() for path in files.values()}) != len(files):
        raise CacheError("Original production records must be distinct")
    if not all(path.is_file() and not path.is_symlink() for path in files.values()):
        raise CacheError("Provenance sidecar missing or invalid")
    pins = {key: sha_size(path) for key, path in files.items()}
    storage = json.loads(files["storage_manifest"].read_text(encoding="utf-8"))
    source = decode_manifest(media_name, storage["files"][media_name])
    if (source.sha256, source.size) != (media_sha256, media_size):
        raise CacheError("Storage manifest points to different media")
    validate_maker(files["maker_manifest"], files["frame_records"], media_sha256)
    if any(sha_size(path) != pins[key] for key, path in files.items()):
        raise CacheError("A production record changed during validation")
    return {"media": {"name": media_name, "sha256": media_sha256, "bytes": media_size},
            "records": {key: {"name": files[key].name, "sha256": digest, "bytes": size}
                        for key, (digest, size) in pins.items()}}


def require_remote_readback(bundle, actual):
    """Return the handoff barrier only after every receipt matches remote readback."""
    expected = bundle["records"] | {"media": bundle["media"]}
    if actual != expected:
        raise CacheError("Durable media and original production records are not all read back")
    return {"durable_provenance_verified": True, **bundle}
