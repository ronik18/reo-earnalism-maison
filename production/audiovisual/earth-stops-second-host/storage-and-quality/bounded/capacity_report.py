"""Project output from samples and report whether the existing volume can admit a job."""
from dataclasses import asdict
import shutil

from bounded_cache import CacheError, MIN_FLOOR, forecast


def projected_output_bytes(frame_count, samples, *, safety_percent):
    """Use the largest observed bytes/frame across representative encode samples.

    The projection is a reservation, since a CRF encoder has no deterministic size
    bound from clip length alone. The live size guard still applies.
    """
    if type(frame_count) is not int or frame_count <= 0 or type(safety_percent) is not int or safety_percent < 100:
        raise CacheError("Invalid frame count or output safety factor")
    samples = tuple(samples)
    if not samples:
        raise CacheError("No same-profile encode samples")
    for size, frames in samples:
        if type(size) is not int or size <= 0 or type(frames) is not int or frames <= 0:
            raise CacheError("Invalid output calibration sample")
    return max((size * frame_count * safety_percent + 100 * frames - 1) // (100 * frames)
               for size, frames in samples)


def assess_volume(root, sources, *, output, temporary, existing_reserved=0, alert_headroom=0,
                  floor=MIN_FLOOR, free_bytes=None, prefetch=True):
    if type(existing_reserved) is not int or existing_reserved < 0:
        raise CacheError("Invalid current volume reservation")
    if type(alert_headroom) is not int or alert_headroom < 0:
        raise CacheError("Invalid early-warning threshold")
    cap = forecast(sources, output=output, temporary=temporary, floor=floor, prefetch=prefetch)
    free = shutil.disk_usage(root).free if free_bytes is None else free_bytes
    bounded = cap.minimum_free + existing_reserved
    full = cap.floor + cap.output + cap.temporary + sum(s.size for s in sources) + existing_reserved
    headroom = free - bounded
    return {**asdict(cap), "free_bytes": free, "other_reserved_bytes": existing_reserved,
            "bounded_required_bytes": bounded, "full_staging_required_bytes": full,
            "bounded_headroom_bytes": headroom,
            "status": "HOLD" if headroom < 0 else "EARLY_CAPACITY_WARNING" if headroom < alert_headroom else "CAPACITY_AVAILABLE"}
