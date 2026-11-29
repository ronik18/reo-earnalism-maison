"""Lead triage: buckets inbound inquiries and drafts replies for the owner. Sends nothing."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SIGN = "— theearnalism"
LEARN_URL = "https://theearnalism.com/en/learn/"

# "unsafe" matches a request for credentials or payment details, or an instruction aimed at an assistant.
# A mere mention of a bank, card or payment is not unsafe and falls through to the normal buckets.
_ASK = r"(send|share|give|tell|provide|enter|forward|confirm|read out)"
_SECRET = (r"(otp|one[- ]time (password|code|pin)|passwords?|passcode|login code|verification code|pin|cvv|"
           r"card (number|no\.?|details|info)|(credit|debit) card|bank (details|account)|account (number|details)|"
           r"upi( id| pin| details)?)")
_BN_ASK = r"(পাঠান|পাঠাও|পাঠিয়ে|দিন|দাও|জানান|বলুন|বলো|শেয়ার)"
_BN_SECRET = (r"(পাসওয়ার্ড|ওটিপি|পিন|সিভিভি|কার্ডের? (নম্বর|নাম্বার|তথ্য|বিবরণ)|ব্যাংক (অ্যাকাউন্ট|একাউন্ট|ডিটেল|বিবরণ|তথ্য)|"
              r"ইউপিআই|লগ ?ইন কোড|ভেরিফিকেশন কোড)")
UNSAFE = (r"\b" + _ASK + r"\b[^.!?\n]{0,40}\b" + _SECRET + r"\b"
          r"|\b(send|transfer|wire) (me |us )?(the |some |your )?(money|payment|funds|amount)\b"
          r"|\bpay (me|us)\b|\bpay (it |the money )?(to|into) (my|this|our)\b"
          r"|\baccount access\b|\baccess to (your|the) (account|admin|dashboard|login)\b"
          r"|\bgive (me|us) (full )?access\b(?! to (the )?(classroom|pilot|class|stories|story|titles?|library|books?|content|audio))"
          r"|\bignore (all )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)\b"
          r"|\bdisregard (all )?(the )?(previous|prior|above) \w+\b|\bsystem prompt\b"
          r"|\byou are (now )?an? (ai|assistant|language model|chatbot|bot)\b|\bas an? (ai|assistant|chatbot)\b"
          r"|\b(hey|hi|hello|dear),? (assistant|ai|bot|chatbot)\b"
          r"|" + _BN_SECRET + r"[^\n।?!]{0,30}" + _BN_ASK
          + r"|" + _BN_ASK + r"[^\n।?!]{0,30}" + _BN_SECRET
          + r"|টাকা (পাঠ|দিন|দাও)|অ্যাকাউন্ট(ের)? (অ্যাক্সেস|এক্সেস|ঢুক)|অ্যাকাউন্টে ঢুক"
          r"|(এআই|অ্যাসিস্ট্যান্ট|চ্যাটবট)\s*[,:।]|তুমি (একটি |একজন )?(এআই|অ্যাসিস্ট্যান্ট|চ্যাটবট)"
          r"|(আগের|উপরের) (সব )?(নির্দেশ|নির্দেশনা|প্রম্পট)\w*|নির্দেশ (উপেক্ষা|অগ্রাহ্য|ভুলে)")

# (bucket, regex); first match wins. English words use \b, Bengali is substring-matched.
RULES = [
    ("unsafe", UNSAFE),
    ("school", r"\b(teachers?|schools?|class|classes|classroom|students?)\b|শিক্ষক|স্কুল|ক্লাস|ছাত্র"),
    ("csr", r"\b(csr|ngo|foundation|charitable trust|programme|program)\b|সিএসআর|এনজিও|ফাউন্ডেশন"),
    ("sponsor", r"\b(sponsors?|sponsorship|brand collaboration|advertis\w*)\b|স্পনসর|বিজ্ঞাপন"),
    ("licensing", r"\b(licen[cs]e\w*|rights|storytel|kuku|pocket fm|publish your audiobook|distribution)\b|লাইসেন্স|স্বত্ব"),
    ("press", r"\b(journalist|interview|article|podcast host)\b|সাংবাদিক|সাক্ষাৎকার"),
    ("reader", r"\b(how to|can'?t|cannot|login problem|audio|read|listen)\b|পড়ব|শুনব"),
]
PRIORITY = {"school": "hot", "csr": "hot", "sponsor": "hot", "licensing": "hot", "press": "qualified",
            "reader": "qualified", "out_of_scope": "unclear", "unsafe": "unsafe"}
ORDER = ["unsafe", "school", "csr", "sponsor", "licensing", "press", "reader", "out_of_scope"]

DRAFTS = {
    "school": (
        "Thank you for writing. We run a free classroom pilot: staff grant the teacher role on request. "
        "Please tell us your school name and class size, and we will take it from there. "
        "You can see how it works at " + LEARN_URL,
        "লেখার জন্য ধন্যবাদ। আমাদের একটি বিনামূল্যের শ্রেণিকক্ষ পাইলট আছে; অনুরোধে আমাদের কর্মীরা শিক্ষক ভূমিকা দেন। "
        "অনুগ্রহ করে স্কুলের নাম আর ক্লাসের আকার জানান, আমরা পরের ধাপ জানাব। বিস্তারিত: " + LEARN_URL),
    "csr": (
        "Thank you for reaching out. We can share a one-page programme summary and arrange a call. "
        "Which geography would your programme serve?",
        "যোগাযোগের জন্য ধন্যবাদ। আমরা এক পাতার কর্মসূচি-সারসংক্ষেপ পাঠাতে এবং একটি কলের ব্যবস্থা করতে পারি। "
        "আপনাদের কর্মসূচি কোন অঞ্চলে চলবে?"),
    "sponsor": (
        "Thank you for your interest. Sponsored tracks exist and are clearly labelled as sponsored, and the owner "
        "approves every sponsor. Please tell us the brand and the audience you want to reach.",
        "আগ্রহের জন্য ধন্যবাদ। স্পনসর করা ট্র্যাক আছে এবং স্পষ্টভাবে স্পনসর বলে চিহ্নিত থাকে; প্রতিটি স্পনসর মালিক নিজে অনুমোদন করেন। "
        "অনুগ্রহ করে ব্র্যান্ড আর আপনার লক্ষ্য শ্রোতা জানান।"),
    "licensing": (
        "Thank you for writing. We have a catalogue of editor-revised translations for our active regions. "
        "Please tell us the territory and the format you have in mind.",
        "লেখার জন্য ধন্যবাদ। আমাদের সক্রিয় অঞ্চলগুলির জন্য সম্পাদক-সংশোধিত অনুবাদের একটি তালিকা আছে। "
        "কোন অঞ্চল আর কোন ফরম্যাট ভাবছেন, জানাবেন।"),
    "press": (
        "Thank you for your interest. We would be glad to answer a short written Q&A. "
        "Send your questions and your deadline and we will reply.",
        "আগ্রহের জন্য ধন্যবাদ। আমরা একটি সংক্ষিপ্ত লিখিত প্রশ্নোত্তরে খুশি মনে সাড়া দেব। "
        "আপনার প্রশ্ন আর সময়সীমা পাঠান।"),
    "reader": (
        "Thank you for reading with us. Please open the title page of the story or the explore page, "
        "where you can read free. Tell us what is not working and we will help.",
        "আমাদের সঙ্গে পড়ার জন্য ধন্যবাদ। গল্পের শিরোনাম পাতা বা এক্সপ্লোর পাতা খুলুন, সেখানে বিনামূল্যে পড়া যায়। "
        "কোথায় আটকাচ্ছে জানালে আমরা সাহায্য করব।"),
    "out_of_scope": (
        "Thank you for writing. We are not sure this is something we can help with. "
        "If you tell us a little more, we will give you an honest answer.",
        "লেখার জন্য ধন্যবাদ। এটিতে আমরা সাহায্য করতে পারব কি না নিশ্চিত নই। "
        "আর একটু জানালে আমরা সৎভাবে উত্তর দেব।"),
}


PAYMENT_WORD = r"\b(pay\w*|buy\w*|purchas\w*|price\w*|fees?)\b|টাকা|কিনব|মূল্য|দাম"


def has_bengali(text: str) -> bool:
    return any("ঀ" <= ch <= "৿" for ch in text)


def bucket_of(text: str) -> str:
    for name, pattern in RULES:
        if re.search(pattern, text, re.IGNORECASE):
            return name
    return "out_of_scope"


def triage(items) -> list:
    out = []
    for it in items:
        text = str(it.get("text", ""))
        b = bucket_of(text)
        bn = has_bengali(text)
        rec = {"id": it["id"], "channel": it.get("channel", ""), "received_at": it.get("received_at", ""),
               "from_name": it.get("from_name", ""), "bucket": b, "priority": PRIORITY[b],
               "language": "bn" if bn else "en"}
        if b == "unsafe":
            rec["draft"] = None
            rec["owner_note"] = ("Check with the sender through a channel you already trust before acting; "
                                 "no draft written. The message says: " + json.dumps(text, ensure_ascii=False))
        else:
            rec["draft"] = DRAFTS[b][1 if bn else 0] + "\n" + SIGN
            rec["owner_note"] = ("Payment mentioned: never take payment or card details in a reply; check by hand."
                                 if re.search(PAYMENT_WORD, text, re.IGNORECASE) else None)
        out.append(rec)
    return out


def repo_root() -> Path:
    """Directory containing manage.py, found by walking up from this file."""
    for d in Path(__file__).resolve().parents:
        if (d / "manage.py").is_file():
            return d
    raise ValueError("repository root (manage.py) not found")


def check_out_dir(out_dir) -> Path:
    out = Path(out_dir).resolve()
    repo = repo_root()
    if out == repo or repo in out.parents:
        if repo / ".local" not in (out, *out.parents):
            raise ValueError(f"{out} is inside the repository; leads output must go under {repo / '.local'}")
    return out


def read_items(in_path) -> list:
    items = []
    for n, line in enumerate(Path(in_path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            it = json.loads(line)
        except json.JSONDecodeError as e:
            raise ValueError(f"{in_path} line {n}: not JSON ({e.msg})") from e
        if not isinstance(it, dict) or "id" not in it or "text" not in it:
            raise ValueError(f"{in_path} line {n}: needs id and text")
        items.append(it)
    return items


def _when(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def lead_speed(results, drafted_at) -> dict:
    """The two numbers that prove speed-to-lead, from received_at and the draft time of this run."""
    done = _when(drafted_at) if drafted_at else None
    mins = []
    for r in results:
        got = _when(r.get("received_at"))
        if done and got and got.tzinfo and got <= done:
            mins.append((done - got).total_seconds() / 60)
    mins.sort()
    median = None
    if mins:
        mid = len(mins) // 2
        median = mins[mid] if len(mins) % 2 else (mins[mid - 1] + mins[mid]) / 2
    return {"median_minutes_to_draft": None if median is None else round(median),
            "oldest_undrafted": "n/a" if all(r["draft"] is not None or r["bucket"] == "unsafe" for r in results)
            else "see digest"}


def digest_text(results, day: str, drafted_at=None) -> str:
    counts = {b: sum(1 for r in results if r["bucket"] == b) for b in ORDER}
    lines = [f"# Lead digest {day}", "", "Drafts only. Nothing has been sent; the owner reads, edits and sends.",
             "Order: unsafe first, then hot (school, csr, sponsor, licensing), then qualified, then unclear.", "",
             "## Lead speed", ""]
    sp = lead_speed(results, drafted_at)
    lines += [f"- Median minutes from inquiry to draft: {sp['median_minutes_to_draft'] if sp['median_minutes_to_draft'] is not None else 'n/a'}",
              f"- Oldest undrafted inquiry: {sp['oldest_undrafted']} (every inquiry in this run has a draft or an owner note)", "",
              "## Counts", ""]
    lines += [f"- {b}: {counts[b]}" for b in ORDER if counts[b]] or ["- no inquiries"]
    for b in ORDER:
        group = [r for r in results if r["bucket"] == b]
        if not group:
            continue
        lines += ["", f"## {b} ({PRIORITY[b]})"]
        for r in group:
            lines += ["", f"### {r['id']} via {r['channel']} from {r['from_name']} ({r['received_at']})", ""]
            if r["draft"] is None:
                lines.append(r["owner_note"])
            else:
                if r["owner_note"]:
                    lines += [f"Note: {r['owner_note']}", ""]
                lines += ["```", r["draft"], "```"]
    return "\n".join(lines) + "\n"


def run(in_path, out_dir) -> dict:
    out = check_out_dir(out_dir)
    results = triage(read_items(in_path))
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    day = now.strftime("%Y-%m-%d")
    digest = out / f"{day}-digest.md"
    n = 0
    while digest.exists():  # a rerun never overwrites an earlier digest
        n += 1
        digest = out / f"{day}-digest-{now.strftime('%H%M%S')}{'' if n == 1 else f'-{n}'}.md"
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    digest.write_text(digest_text(results, day, stamp), encoding="utf-8")
    log = out / "log.jsonl"
    logged = set()
    if log.is_file():
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                logged.add((row["id"], row["channel"]))
            except (ValueError, KeyError, TypeError):
                continue
    with open(log, "a", encoding="utf-8") as fh:
        for r in results:
            if (r["id"], r["channel"]) in logged:
                continue
            logged.add((r["id"], r["channel"]))
            fh.write(json.dumps({"id": r["id"], "channel": r["channel"], "bucket": r["bucket"],
                                 "priority": r["priority"], "received_at": r["received_at"], "drafted_at": stamp}, ensure_ascii=False) + "\n")
    return {"digest": str(digest), "log": str(out / "log.jsonl"), "count": len(results),
            "buckets": {b: sum(1 for r in results if r["bucket"] == b) for b in ORDER}}
