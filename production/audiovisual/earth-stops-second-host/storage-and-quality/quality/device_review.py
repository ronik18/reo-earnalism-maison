"""Validate the evidence shape for multi-device review inside the existing release gate.

A device receipt labels a review of the exact release candidate. The caller validates
the reviewer identities and signatures through the existing approval mechanism.
This function never confers publication, rights, or content-clearance authority.
"""
from datetime import datetime
import re

REQUIRED_DEVICES = frozenset({"mobile_phone", "laptop_14_inch", "desktop_monitor", "large_screen"})
REQUIRED_CHECKS = frozenset({
    "full_speed_picture", "intelligible_audio", "captions", "graphics_legibility",
    "colour_and_detail", "motion_and_cuts", "subtitles_and_disclosures",
})
DIGEST = re.compile(r"[a-f0-9]{64}")


def device_refusals(master_sha256, media, records, *, approval_verified):
    """Return refusal descriptions. Each active result is bound to a device and exact media."""
    if not isinstance(master_sha256, str) or not DIGEST.fullmatch(master_sha256):
        return ["The master SHA-256 is absent or invalid"]
    if not isinstance(media, dict) or type(media.get("frames")) is not int or media["frames"] <= 0:
        return ["The exact master frame count is absent or invalid"]
    if not isinstance(records, list):
        return ["Device review receipts are absent"]
    bad, seen, independent = [], set(), False
    for record in records:
        if not isinstance(record, dict):
            bad.append("A device review receipt is invalid")
            continue
        device = record.get("device")
        if not isinstance(device, str) or device not in REQUIRED_DEVICES or device in seen:
            bad.append("A device review is duplicated or names an unsupported device")
            continue
        seen.add(device)
        if record.get("master_sha256") != master_sha256 or record.get("reviewed_frames") != media["frames"]:
            bad.append(f"{device}: review does not cover the exact complete master")
        if record.get("verdict") != "PASS":
            bad.append(f"{device}: review is on hold or failed")
        if not all(isinstance(record.get(field), str) and record[field].strip()
                   for field in ("reviewer", "player", "display", "audio_route")):
            bad.append(f"{device}: reviewer or playback setup is unrecorded")
        checked = record.get("checks")
        if not isinstance(checked, dict) or not all(checked.get(key) is True for key in REQUIRED_CHECKS):
            bad.append(f"{device}: a required viewing or listening check is incomplete")
        try:
            when = datetime.fromisoformat(record["reviewed_at"].replace("Z", "+00:00"))
            if when.utcoffset() is None:
                raise ValueError
        except (AttributeError, KeyError, TypeError, ValueError):
            bad.append(f"{device}: review timestamp is absent or lacks a timezone")
        verified = approval_verified(record)
        if verified not in {"OWNER", "INDEPENDENT_REVIEWER"}:
            bad.append(f"{device}: receipt has no verified owner or independent reviewer")
        independent |= verified == "INDEPENDENT_REVIEWER"
    bad += [f"{device}: a review is missing" for device in sorted(REQUIRED_DEVICES - seen)]
    if not independent:
        bad.append("Independent device review is missing")
    return bad
