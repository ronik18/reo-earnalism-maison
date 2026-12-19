"""Verify and stage an immutable ordered media selection within a disk budget.

An adapter supplies HEAD metadata and a bounded stream for each exact object key.
The caller supplies the approved selection and keeps its existing acceptance gates.
No code in this module lists keys, writes to the bucket, or chooses a source.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import BinaryIO, Protocol

MIB = 1024**2
CHUNK = MIB
MIN_FLOOR = 6 * 1024**3 + 128 * MIB
DIGEST = re.compile(r"[a-f0-9]{64}")
SUFFIX = re.compile(r"\.(mov|mp4|mkv|wav|flac|m4a|webm)")
MAX_PARTS = 10000


class CacheError(RuntimeError):
    pass


@dataclass(frozen=True)
class Part:
    key: str
    size: int
    sha256: str


@dataclass(frozen=True)
class Source:
    filename: str
    size: int
    sha256: str
    parts: tuple[Part, ...]


def sha_size(path):
    with Path(path).open("rb") as stream:
        digest = hashlib.sha256()
        size = 0
        while chunk := stream.read(CHUNK):
            size += len(chunk)
            digest.update(chunk)
        return digest.hexdigest(), size


def decode_manifest(filename, entry):
    suffix = Path(filename).suffix
    digest = entry["sha256"]
    size = entry["bytes"]
    if (filename != Path(filename).name or filename.startswith(".") or not SUFFIX.fullmatch(suffix)
            or not DIGEST.fullmatch(digest) or type(size) is not int or size <= 0):
        raise CacheError("Invalid source pin")
    key = f"media/sha256/{digest[:2]}/{digest}{suffix}"
    if entry["key"] != key:
        raise CacheError("Object key differs from source pin")
    if "parts" not in entry:
        return Source(filename, size, digest, (Part(key, size, digest),))
    parts = entry["parts"]
    if not 1 <= len(parts) <= MAX_PARTS:
        raise CacheError("Invalid number of parts")
    pins = []
    for index, part in enumerate(parts, 1):
        part_size, part_digest = part["bytes"], part["sha256"]
        if type(part_size) is not int or part_size <= 0 or not DIGEST.fullmatch(part_digest):
            raise CacheError("Invalid part pin")
        pins.append(Part(f"{key}.part-{index:04d}-of-{len(parts):04d}", part_size, part_digest))
    if sum(part.size for part in pins) != size:
        raise CacheError("Part sizes differ from source pin")
    return Source(filename, size, digest, tuple(pins))


class Reader(Protocol):
    def stat(self, key: str) -> tuple[int, str]:
        """Return object size and storage class. Unknown metadata must fail closed."""
    def open(self, key: str) -> BinaryIO:
        """Return an authenticated read stream for the exact key, without automatic retries."""


def preflight(sources, reader):
    if not sources:
        raise CacheError("Empty source selection")
    checked = {}
    for source in sources:
        for part in source.parts:
            if part.key not in checked:
                checked[part.key] = reader.stat(part.key)
            size, storage_class = checked[part.key]
            if size != part.size or storage_class != "Standard":
                raise CacheError("Source size or Standard storage verification failed")
    return len(checked)


@dataclass(frozen=True)
class Capacity:
    floor: int
    output: int
    temporary: int
    cache: int

    @property
    def minimum_free(self):
        return self.floor + self.output + self.temporary + self.cache

    def __post_init__(self):
        values = (self.floor, self.output, self.temporary, self.cache)
        if any(type(value) is not int or value <= 0 for value in values) or self.floor < MIN_FLOOR:
            raise CacheError("Invalid capacity reservation or disk floor")


def cache_peak(sources, *, prefetch):
    if prefetch:
        return max(
            source.size + (sources[index + 1].size if index + 1 < len(sources) else 0)
            for index, source in enumerate(sources)
        )
    return max(source.size for source in sources)


def forecast(sources, *, output, temporary, floor=MIN_FLOOR, prefetch=True):
    return Capacity(floor, output, temporary, cache_peak(sources, prefetch=prefetch))


@contextmanager
def host_lease(lease):
    """Use the one agreed lock for cooperating writers on this volume."""
    fd = os.open(lease, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(fd, "rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise CacheError("The storage lease is held by another job") from None
        yield


class AssemblyCache:
    def __init__(self, directory, sources, reader, capacity, *, used_output=lambda: 0, free_bytes=None):
        self.directory = Path(directory)
        self.sources = tuple(sources)
        self.reader = reader
        self.capacity = capacity
        self.used_output = used_output
        self.free_bytes = free_bytes or (lambda: shutil.disk_usage(self.directory).free)

    def guard(self, incoming=0):
        output_bytes = self.used_output()
        if output_bytes >= self.capacity.output:
            raise CacheError("Output exceeded its reservation")
        reserved = self.capacity.floor + self.capacity.temporary + self.capacity.output - output_bytes
        if self.free_bytes() < reserved + incoming:
            raise CacheError("Storage fell below the protected floor plus remaining reservations")

    def stage(self, index, source):
        self.guard(source.size)
        path = self.directory / f"{index:04d}{Path(source.filename).suffix}"
        whole = hashlib.sha256()
        with path.open("xb") as dst:
            for part in source.parts:
                digest = hashlib.sha256()
                remaining = part.size
                with self.reader.open(part.key) as src:
                    while remaining:
                        chunk = src.read(min(remaining, CHUNK))
                        if not chunk or len(chunk) > min(remaining, CHUNK):
                            raise CacheError("Invalid or incomplete object stream")
                        self.guard(len(chunk))
                        dst.write(chunk)
                        remaining -= len(chunk)
                        whole.update(chunk)
                        digest.update(chunk)
                    if src.read(1) or digest.hexdigest() != part.sha256:
                        raise CacheError("Object differs from its byte or SHA-256 pin")
            dst.flush()
            os.fsync(dst.fileno())
        if whole.hexdigest() != source.sha256 or path.stat().st_size != source.size:
            raise CacheError("Reassembled source differs from its pin")
        return path

    def consume(self, decode, *, prefetch=True):
        """Decode the selected sources in order, with optional one-file lookahead."""
        if self.free_bytes() < self.capacity.minimum_free:
            raise CacheError("Insufficient free space for the forecast before retrieval")
        if cache_peak(self.sources, prefetch=prefetch) > self.capacity.cache:
            raise CacheError("Selected source window exceeds the cache reservation")
        verified = preflight(self.sources, self.reader)

        def decode_verified(index, source, path):
            if sha_size(path) != (source.sha256, source.size):
                raise CacheError("Cache changed between staging and decoding")
            self.guard()
            decode(index, path)
            path.unlink()  # Only this run's private copy of a verified, recoverable object.

        if not prefetch:
            for index, source in enumerate(self.sources):
                decode_verified(index, source, self.stage(index, source))
            return verified

        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(self.stage, 0, self.sources[0])
            for index, source in enumerate(self.sources):
                path = pending.result()
                if index + 1 < len(self.sources):
                    pending = executor.submit(self.stage, index + 1, self.sources[index + 1])
                decode_verified(index, source, path)
        return verified


@contextmanager
def cache_workspace(root, lease, selection):
    """Crashed jobs leave a named private scratch directory and immutable selection receipt."""
    with host_lease(lease):
        with tempfile.TemporaryDirectory(dir=root, prefix="eav-assembly-cache-") as tmp:
            directory = Path(tmp)
            (directory / "selection.json").write_text(json.dumps(selection, sort_keys=True) + "\n")
            yield directory
