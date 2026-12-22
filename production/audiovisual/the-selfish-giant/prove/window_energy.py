"""Local 20 ms energy evidence; no word ends, floor assignment or cut approval.

CLI: python window_energy.py EXISTING_SG_TAKE.mp3 NEW_EVIDENCE.json
The CLI pins f01s010. export_energy's explicit parameters support CPU fixtures.
Requires existing ffmpeg/ffprobe; never downloads audio, models or dependencies.
"""
import argparse
import array
import hashlib
import json
import math
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time
from datetime import datetime, timezone

SG_SHA256 = "9eeb4785ee7e95aa25c5048d5ff1a06de0881a6dd48179bdbea49fdc85458220"
SG_SAMPLES = 3552696
RATE = 44100
WINDOW = 882
MAX_SAMPLES = 5_000_000


class EnergyError(ValueError):
    pass


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _capture(argv, limit, timeout):
    """Bound both pipes and elapsed time; do not retain or expose raw diagnostics."""
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ, "out")
    selector.register(process.stderr, selectors.EVENT_READ, "err")
    output, stderr_bytes = bytearray(), 0
    deadline = time.monotonic() + timeout
    try:
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise EnergyError("tool watchdog expired")
            for key, _ in selector.select(min(remaining, .25)):
                block = os.read(key.fileobj.fileno(), 65536)
                if not block:
                    selector.unregister(key.fileobj)
                elif key.data == "out":
                    if len(output) + len(block) > limit:
                        raise EnergyError("tool output exceeds bound")
                    output.extend(block)
                else:
                    stderr_bytes += len(block)
                    if stderr_bytes > 65536:
                        raise EnergyError("tool diagnostics exceed bound")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise EnergyError("tool watchdog expired")
        try:
            rc = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            raise EnergyError("tool watchdog expired") from None
        if rc:
            raise EnergyError(f"tool failed (exit {rc}, diagnostic bytes {stderr_bytes})")
        return bytes(output)
    finally:
        selector.close()
        if process.poll() is None:
            process.kill()
        process.wait()
        process.stdout.close()
        process.stderr.close()


def measure_pcm(raw, *, rate=RATE, window=WINDOW):
    """Pure measurement of mono little-endian float32, sample0=0; null dB means digital zero."""
    if type(rate) is not int or rate <= 0 or type(window) is not int or window <= 0:
        raise EnergyError("positive integer rate/window required")
    if not raw or len(raw) % 4 or len(raw) > MAX_SAMPLES * 4:
        raise EnergyError("invalid or excessive float32 data")
    samples = array.array("f")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    if any(not math.isfinite(x) for x in samples):
        raise EnergyError("nonfinite PCM")
    rows = []
    for start in range(0, len(samples), window):
        part = samples[start:start + window]
        rms = math.sqrt(math.fsum(float(x) * x for x in part) / len(part))
        peak = max(abs(x) for x in part)
        rows.append({"start_sample": start, "end_sample_exclusive": start + len(part),
                     "samples": len(part), "start_s_exact": f"{start}/{rate}",
                     "end_s_exact": f"{start + len(part)}/{rate}",
                     "rms_dbfs": 20 * math.log10(rms) if rms else None,
                     "peak_dbfs": 20 * math.log10(peak) if peak else None,
                     "digital_zero": peak == 0, "partial": len(part) != window})
    return rows


def _write_exclusive(path, document):
    created_inode = None
    try:
        with path.open("x", encoding="utf-8") as stream:
            stat = os.fstat(stream.fileno())
            created_inode = (stat.st_dev, stat.st_ino)
            json.dump(document, stream, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        if created_inode is not None:
            try:
                stat = path.stat()
                if (stat.st_dev, stat.st_ino) == created_inode:
                    path.unlink()
            except FileNotFoundError:
                pass
        raise


def export_energy(source, output, *, expected_sha256, expected_samples, timeout=120):
    """Validate, decode once with bounds, recheck source, then exclusively write evidence."""
    source, output = Path(source), Path(output)
    if (not isinstance(expected_sha256, str) or len(expected_sha256) != 64
            or any(c not in "0123456789abcdef" for c in expected_sha256)
            or type(expected_samples) is not int or not 0 < expected_samples <= MAX_SAMPLES
            or not isinstance(timeout, (int, float)) or isinstance(timeout, bool)
            or not math.isfinite(timeout) or not 0 < timeout <= 120):
        raise EnergyError("invalid expected pins or watchdog")
    if output.exists():
        raise FileExistsError("refusing existing output")
    before = file_sha256(source)
    if before != expected_sha256:
        raise EnergyError("source hash mismatch")
    version = _capture(["ffmpeg", "-version"], 65536, timeout).decode().splitlines()[0]
    probe = json.loads(_capture(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_name,sample_rate,channels,start_time,start_pts,duration:format=start_time,duration",
        "-of", "json", str(source)], 65536, timeout))
    audio = [row for row in probe.get("streams", []) if row.get("sample_rate")]
    if len(audio) != 1 or int(audio[0]["sample_rate"]) != RATE or audio[0].get("channels") != 1:
        raise EnergyError("original mono 44100Hz source required; no silent conversion")
    raw = _capture(["ffmpeg", "-v", "error", "-threads", "1", "-i", str(source),
        "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"],
        expected_samples * 4 + 4, timeout)
    if len(raw) != expected_samples * 4:
        raise EnergyError("decoded sample count mismatch")
    rows = measure_pcm(raw)
    after = file_sha256(source)
    if after != before:
        raise EnergyError("source changed during measurement")
    document = {"schema": "eav.take-window-energy/1", "at": datetime.now(timezone.utc).isoformat(),
        "take_sha256": before, "source_after_sha256": after, "decoder": version, "probe": probe,
        "sample_rate_hz": RATE, "channels": 1, "window_samples": WINDOW,
        "decoded_samples": expected_samples, "PCM_f32le_sha256": hashlib.sha256(raw).hexdigest(),
        "timebase": "decoded sample0=0; no container-start padding added",
        "full_windows": sum(not row["partial"] for row in rows),
        "final_partial_samples": rows[-1]["samples"] if rows[-1]["partial"] else 0,
        "rows": rows, "take_noise_floor_dbfs": None, "cut_assignment": None,
        "limits": "Energy only. No word ends, floor calibration, listening or cut approval. Null dB denotes exact digital zero."}
    _write_exclusive(output, document)
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    export_energy(args.source, args.output, expected_sha256=SG_SHA256, expected_samples=SG_SAMPLES)


if __name__ == "__main__":
    main()
