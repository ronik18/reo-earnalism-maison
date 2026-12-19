"""Private screening packets and evidence checks for the existing EAV review flow."""
from pathlib import Path
import argparse
import hashlib
import json
import re

PROFILES = {
    "earth_flagship": ("U28.20", "U15.11", "What stopped, what continued, and whose speed was shown?"),
    "science_of_everything": ("U8.2", "U8.14", "What changed before the drop fell?"),
    "what_if": ("U8.16", "U15.11", "What changed physically, and what changed only in the view?"),
    "forgotten_worlds": ("U8.18", "U8.19", "Which detail is documented, and which is a reconstruction?"),
    "stories_that_stay": ("U8.21", "U15.12", "Which gesture or pause changed how you understood the relationship?"),
    "mythology": ("U16.11", "U27.4", "What relationship or obligation changed in this telling?"),
}
QUESTIONS = {
    "recall": "What happened, in your own words? What remains unclear?",
    "attention": "Where did you first have to work to follow, or feel like stopping?",
    "feeling": "What did you feel? Which moment, image or sound changed that?",
    "remembered_image": "What image, action or line could belong only to this film?",
    "continue": "Would you choose to watch more? What earned that response?",
}
MEASURES = ("story_satisfaction", "visual_appeal", "listening_pleasure", "learning")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")


def file_sha(path):
    with Path(path).open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def make_packet(profile, candidates):
    """Prepare a balanced anonymous pilot and a private version key, with exact pins."""
    if profile not in PROFILES or len(candidates) != 2:
        raise ValueError("Choose a known profile and exactly two candidates")
    media = [dict(item) for item in candidates]
    for item in media:
        if set(item) != {"sha256", "frames", "fps", "language", "format"}:
            raise ValueError("Candidate needs exact media metadata")
        if not isinstance(item["sha256"], str) or not DIGEST.fullmatch(item["sha256"]):
            raise ValueError("Candidate needs an exact media hash")
        if type(item["frames"]) is not int or type(item["fps"]) is not int or min(item["frames"], item["fps"]) <= 0:
            raise ValueError("Candidate timing must be positive integer frames and frame rate")
        if not isinstance(item["language"], str) or not item["language"].strip() or item["format"] not in ("16:9","9:16"):
            raise ValueError("Candidate requires language and format")
    if media[0]["sha256"] == media[1]["sha256"]:
        raise ValueError("A comparison requires two distinct candidates")
    if any(media[0][k] != media[1][k] for k in ("frames","fps","language","format")):
        raise ValueError("Match the comparison timing, language and format")
    requirements = PROFILES[profile][:2]
    return {
        "profile": profile,
        "requirements": list(requirements)+["U14.6","U16.4","U27.4","U32.24"],
        "private_binding": {"A":media[0],"B":media[1]},
        "slots": [{"slot":i,"order":"AB" if i%2 else "BA"} for i in range(1,7)],
        "ask_before_showing_other_version": dict(QUESTIONS, lane_question=PROFILES[profile][2]),
        "choices":["first","second","neither"],
        "outcomes":{k:None for k in MEASURES},
        "satisfaction_forecast":None,
        "attestation":"Private diagnostic only; existing independent and release requirements apply."
    }


def response_refusals(packet, response, *, human_verified):
    if not isinstance(response, dict):
        return ["Viewing response is missing"]
    slot=response.get("slot")
    assignment=next((x for x in packet["slots"] if x["slot"]==slot),None)
    if not assignment or response.get("order") != assignment["order"]:
        return ["Use the assigned anonymous presentation order"]
    first=packet["private_binding"][assignment["order"][0]]
    if response.get("first_sha256")!=first["sha256"] or response.get("viewed_frames")!=first["frames"]:
        return ["Response must cover the full first version and bind its exact hash"]
    second=packet["private_binding"][assignment["order"][1]]
    errors=[]
    if response.get("second_sha256")!=second["sha256"] or response.get("second_viewed_frames")!=second["frames"]:
        errors.append("Comparison choice requires full viewing of the exact second version")
    if (response.get("played_at_normal_speed") is not True or response.get("sound_heard") is not True
            or response.get("recorded_before_second") is not True or not human_verified(response)):
        errors.append("Record an actual verified human's normal-speed listening and unaided response")
    if any(not isinstance(response.get(k),str) or not response[k].strip() for k in QUESTIONS):
        errors.append("Record the viewer's words for each unaided question")
    if response.get("preference") not in packet["choices"]:
        errors.append("Capture the comparison choice after both viewings")
    return errors


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile',choices=PROFILES)
    parser.add_argument('candidate_a',type=Path)
    parser.add_argument('candidate_b',type=Path)
    parser.add_argument('--frames',type=int,required=True)
    parser.add_argument('--fps',type=int,required=True)
    parser.add_argument('--language',required=True)
    parser.add_argument('--format',choices=('16:9','9:16'),required=True)
    parser.add_argument('--output',type=Path,required=True)
    o=parser.parse_args()
    candidates=[dict(sha256=file_sha(p),frames=o.frames,fps=o.fps,language=o.language,format=o.format)
                for p in (o.candidate_a,o.candidate_b)]
    with o.output.open('x') as f:json.dump(make_packet(o.profile,candidates),f,indent=2)


if __name__=='__main__':
    main()
