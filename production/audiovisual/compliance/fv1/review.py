"""FV-1 intake and first-view review check. Offline only. Never edit a title or authorize release."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software"))
from eav import packaging as fv, prove, sections  # noqa: E402


def inspect(record, *, board, protocol):
    """Only read after blind viewing or when preparing reviewer logistics separately."""
    if (prove._file_sha256(board) != fv.FV1_BOARD or prove._file_sha256(protocol) != fv.FV1_PROTOCOL):
        raise ValueError("protocol or private board changed")
    contract = json.loads(Path(record["contract"]).read_bytes())
    pin = prove.contract_sha256(contract)
    if contract["frozen"]["sha256"] != pin or record["contract_sha256"] != pin:
        raise ValueError("wrong frozen contract")
    section = fv.fv1_section(contract)
    film = Path(record["media"])
    if prove._file_sha256(film) != record["sha256"]:
        raise ValueError("wrong export")
    evidence = {}
    for item in record["evidence"]:
        actual = prove._file_sha256(Path(item["path"]))
        if actual != item["sha256"]:
            raise ValueError("changed supporting observation")
        evidence[item["id"]] = actual
    subject = fv.fv1_subject(record["sha256"], pin, section, {"channel_id": None, **record["delivery"]}, {},
                             record["revision"])
    # These packets describe working cuts. They cannot satisfy a full package decision.
    subject.update(scope="excerpt", format=record["format"], frames=record["frames"], fps=record["fps"],
                   language=record["language"], observations=evidence)
    if not record["frames"] > 0 or not record["fps"] > 0:
        raise ValueError("invalid timing")
    cache = hashlib.sha256(json.dumps([subject, record["defects"]], sort_keys=True).encode()).hexdigest()
    for row in record["defects"]:
        if not (0 <= row["first"] <= row["last"] < record["frames"] and row["evidence"] in evidence
                and all(fv._fv_text(row.get(k)) for k in ("id", "consequence", "fix", "retest", "severity"))):
            raise ValueError("unbound finding")
    counts = {k: "INSUFFICIENT EVIDENCE" for k in fv.fv1_criteria(section, contract)}
    return dict(schema="eav.fv1-intake/1", subject=subject, cache_key=cache, references=counts,
                source_ids=[r["id"] for r in sections.references_for(section)],
                creative_target=fv.FV1_TARGET, first_view=None, score=None, acceptance=False,
                disposition="HELD", defects=record["defects"], next_action=record["next_action"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--board", required=True, type=Path)
    ap.add_argument("--protocol", required=True, type=Path)
    ap.add_argument("--private-output", type=Path, required=True)
    args = ap.parse_args()
    doc = inspect(json.loads(args.input.read_bytes()), board=args.board, protocol=args.protocol)
    dest = args.private_output
    if dest.resolve().is_relative_to(ROOT):
        raise ValueError("use a private location outside the repository")
    if dest.exists() and json.loads(dest.read_bytes()) == doc:
        print("FV-1 unchanged, retain prior review", doc["cache_key"])
        return
    with dest.open("x", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(doc["disposition"], doc["cache_key"])


if __name__ == "__main__":
    os.umask(0o077)
    main()
