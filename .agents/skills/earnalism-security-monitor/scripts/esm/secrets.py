"""Secret-shape scanner over tracked files (Task E4, check ``repo.secrets``).

Reads the working-tree copy of every path ``git ls-files`` lists, skips symlinks, binary files (a NUL
byte in the first 8 KiB) and large files (over ``MAX_BYTES``), and reports each finding as file, line and
pattern name only. The matched text is never returned, logged or printed: callers get ``Finding``
tuples that have no field for it.

Allowed findings: ``tests/fixtures/repo/.secret-scan-allow`` lists synthetic fixture files by path
(relative to that fixture directory) and pattern name. An entry applies only to a file inside that
fixture directory, in the skill or its ``.agents`` mirror; it cannot allow anything elsewhere.
Standard library only.
"""
import os
import re
import subprocess
from collections import namedtuple
from pathlib import Path

MAX_BYTES = 2 << 20
SNIFF_BYTES = 8192
SKILL_REL = "skills/earnalism-security-monitor"
FIXTURE_REL = "scripts/tests/fixtures/repo"
FIXTURE_PREFIXES = (f"{SKILL_REL}/{FIXTURE_REL}/", f".agents/{SKILL_REL}/{FIXTURE_REL}/")
ALLOW_FILE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "repo" / ".secret-scan-allow"

Finding = namedtuple("Finding", "path line pattern")  # never the value

# Pattern name -> compiled regex. Shapes follow spec section 9.2 (repo.secrets), plus GitHub tokens and
# the E4 fix round 2 additions below.
PATTERNS = {
    "razorpay_live_key": re.compile(r"\brzp_live_[A-Za-z0-9]{14,}"),
    "paddle_api_key": re.compile(r"\bpdl_[a-z]{3,8}_[A-Za-z0-9_]{24,}"),
    "age_secret_key": re.compile(r"\bAGE-SECRET-KEY-1[0-9A-Z]{58}"),
    "private_key_block": re.compile(r"-----BEGIN (?:(?:RSA|EC|DSA|OPENSSH|ENCRYPTED|PGP) )?PRIVATE KEY(?: BLOCK)?-----"),
    "cloudflare_api_token": re.compile(
        r"(?i)(?<![A-Za-z0-9])(?:cloudflare|cf)[a-z0-9_]*(?:token|api_key|apikey)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_-]{40}(?![A-Za-z0-9_-])"),
    "cloudflare_r2_secret": re.compile(
        r"(?i)(?<![A-Za-z0-9])(?:r2|aws)[a-z0-9_]*secret[a-z0-9_]*[\"']?\s*[:=]\s*[\"']?[0-9a-f]{64}(?![0-9a-f])"),
    "render_api_key": re.compile(r"\brnd_[A-Za-z0-9]{28,}"),
    "neon_api_key": re.compile(r"(?i)\bnapi_[a-z0-9]{40,}"),
    "github_token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})"),
    # E4 fix round 2: a Razorpay key secret named on its own line (live or test), an AWS access key id
    # and a JWT-shaped bearer token (three base64url segments, the first two JSON objects).
    "razorpay_key_secret": re.compile(
        r"(?i)(?<![A-Za-z0-9])razorpay[a-z0-9_]*secret[a-z0-9_]*[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9]{24}(?![A-Za-z0-9])"),
    "aws_access_key_id": re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])"),
    "jwt_token": re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{16,}"),
}
# Razorpay test keys are public-ish on their own; a test key id with a key secret near it is a finding.
RZP_TEST_ID = re.compile(r"\brzp_test_[A-Za-z0-9]{14,}")
RZP_SECRET = re.compile(r"(?i)secret[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9]{24}(?![A-Za-z0-9])")
RZP_WINDOW = 5
# A PostgreSQL URL carrying a literal password (scheme, user, password, host). Not reported: a loopback or
# service-container host (PG_LOCAL_HOSTS); a reserved domain, matched exactly or as a dot-suffix
# (PG_RESERVED_DOMAINS); a password that is wholly a template (PG_TEMPLATE) or an explicit placeholder
# (PG_PLACEHOLDER). A "$" or "{" inside an otherwise literal password is still reported.
PG_URL = re.compile(r"postgres(?:ql)?(?:\+[a-z0-9]+)?://([^\s:/@'\"`<>]+):([^\s@'\"`<>/]+)@([^\s/'\"`<>:?,;)]+)")
PG_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]", "0.0.0.0", "postgres", "db"}
PG_RESERVED_DOMAINS = ("invalid", "example", "test", "localhost", "example.com", "example.org")
PG_TEMPLATE = re.compile(r"^(?:\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|<[^>]*>|\{[^}]*\}|%\([^)]*\)s|\*+|\.\.\.|…)$")
# Root ruling (E4 fix round 1): an explicit placeholder password such as "fake-test-password".
PG_PLACEHOLDER = re.compile(r"^(?:fake|placeholder)-[a-z0-9-]+$")
PATTERN_NAMES = tuple(PATTERNS) + ("razorpay_test_key_with_secret", "postgres_url_with_password")


def _pg_hit(line):
    for m in PG_URL.finditer(line):
        password, host = m.group(2), m.group(3).lower()
        if PG_TEMPLATE.match(password) or PG_PLACEHOLDER.match(password):
            continue
        if host in PG_LOCAL_HOSTS or any(host == d or host.endswith("." + d) for d in PG_RESERVED_DOMAINS):
            continue
        return True
    return False


def scan_text(path, text):
    """Findings in one file's text: (path, 1-based line, pattern name). Never the matched value."""
    lines = text.splitlines()
    found = []
    for number, line in enumerate(lines, 1):
        for name, regex in PATTERNS.items():
            if regex.search(line):
                found.append(Finding(path, number, name))
        if _pg_hit(line):
            found.append(Finding(path, number, "postgres_url_with_password"))
        if RZP_TEST_ID.search(line):
            window = lines[max(0, number - 1 - RZP_WINDOW):number + RZP_WINDOW]
            if any(RZP_SECRET.search(other) for other in window):
                found.append(Finding(path, number, "razorpay_test_key_with_secret"))
    return found


def tracked_files(root):
    out = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), capture_output=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError("git ls-files failed")
    return [p for p in out.stdout.decode("utf-8", "surrogateescape").split("\0") if p]


def load_allow(path=ALLOW_FILE):
    """Set of (fixture-relative path, pattern name). Malformed lines or unknown patterns raise."""
    allow = set()
    if not path.is_file():
        return allow
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or parts[1] not in PATTERN_NAMES or parts[0].startswith("/") or ".." in parts[0].split("/"):
            raise ValueError(f"{path.name} line {number}: expected '<fixture path> <pattern name>'")
        allow.add((parts[0], parts[1]))
    return allow


def allowed(finding, allow):
    for prefix in FIXTURE_PREFIXES:
        if finding.path.startswith(prefix):
            return (finding.path[len(prefix):], finding.pattern) in allow
    return False


def scan_repo(root, paths=None, allow=None):
    """Scan tracked files under ``root``. Returns (findings outside the allow list, stats)."""
    root = Path(root)
    allow = load_allow() if allow is None else allow
    paths = tracked_files(root) if paths is None else paths
    stats = {"tracked": len(paths), "scanned": 0, "skipped_binary": 0, "skipped_large": 0,
             "skipped_symlink": 0, "skipped_missing": 0, "allowed": 0}
    findings = []
    for rel in paths:
        full = root / rel
        if full.is_symlink():
            stats["skipped_symlink"] += 1
            continue
        try:
            size = full.stat().st_size
        except OSError:
            stats["skipped_missing"] += 1
            continue
        if not full.is_file():
            stats["skipped_missing"] += 1
            continue
        if size > MAX_BYTES:
            stats["skipped_large"] += 1
            continue
        try:
            data = full.read_bytes()
        except OSError:
            stats["skipped_missing"] += 1
            continue
        if b"\0" in data[:SNIFF_BYTES]:
            stats["skipped_binary"] += 1
            continue
        stats["scanned"] += 1
        for finding in scan_text(rel, data.decode("utf-8", "replace")):
            if allowed(finding, allow):
                stats["allowed"] += 1
            else:
                findings.append(finding)
    return findings, stats
