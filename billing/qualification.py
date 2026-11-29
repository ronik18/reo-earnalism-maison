"""Attended provider qualification: a shared, fail-closed evidence writer and step runner (spec section 10).

Used by `qualify_razorpay_sandbox` (Task 7) and `qualify_paddle_sandbox` (Task 8). Rules:

- A step is `passed` only with facts the command observed (database rows read after the provider acted); anything
  else is `failed`, `needs_owner` (an attended action, or a wait that timed out) or `not_observed`.
- After the first step that is not `passed`, every later step is `not_observed`: nothing downstream is inferred.
- Evidence never holds secrets or raw emails (`EvidenceUnsafe`, in `step` and again in `write`). Every key and string
  value, at any depth, is NFKC-normalised and percent-decoded, then refused when it contains `@`, a provider credential
  prefix (`rzp_test_`, `rzp_live_`, `whsec_`, `pdl_sdbx_`, `pdl_live_`, `pdl_ntfset_`) or a Bearer/Basic auth shape.
  Keys naming secret|key|token|password|passwd|authorization|credential|cookie|session are refused. Provider object ids
  (`order_`, `pay_`, `rfnd_`, `txn_` ...) are not credentials and are recorded; the buyer is stored only as `buyer_sha256`.
- Error facts carry a `DomainError` code or an exception class name, never a message (messages may echo input).
"""
import hashlib
import json
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path
from urllib.parse import unquote

from django.conf import settings
from django.utils import timezone

from core.api import DomainError

STATUSES = ('passed', 'failed', 'needs_owner', 'not_observed')
SCHEMA_VERSION = 1
_UNSAFE_KEY = re.compile(r'secret|key|token|password|passwd|authorization|credential|cookie|session', re.IGNORECASE)
_UNSAFE_TEXT = re.compile(r'@|rzp_(?:test|live)_|whsec_|pdl_(?:sdbx|live|ntfset)_|\b(?:bearer|basic)\s+\S', re.IGNORECASE)
_SHA = re.compile(r'[0-9a-f]{7,40}')
_sleep = time.sleep  # tests patch billing.qualification._sleep; never the global time.sleep
_clock = time.monotonic


class EvidenceUnsafe(ValueError):
    """A fact would put a secret-like key or an email-like value into evidence."""


class StepOutcome(Exception):
    """Raised by a step to record a status other than `passed`, with the facts that justify it."""
    status = 'failed'

    def __init__(self, **facts):
        super().__init__(self.status)
        self.facts = facts


class StepFailed(StepOutcome):
    status = 'failed'


class NeedsOwner(StepOutcome):
    status = 'needs_owner'


def sha256_email(email):
    return hashlib.sha256((email or '').strip().casefold().encode()).hexdigest()


def _normalised(text):
    """NFKC (fullwidth ＠ -> @) and repeated percent-decoding (%40, %2540 -> @), bounded."""
    for _ in range(5):
        decoded = unicodedata.normalize('NFKC', unquote(unicodedata.normalize('NFKC', text)))
        if decoded == text:
            break
        text = decoded
    return text


def _unsafe_text(text):
    return bool(_UNSAFE_TEXT.search(text) or _UNSAFE_TEXT.search(_normalised(text)))


def _check(value, path='facts'):
    if isinstance(value, dict):
        for key, item in value.items():
            # The key is refused before it joins `path`, so an unsafe key never reaches an error message.
            if not isinstance(key, str) or _unsafe_text(key) or _UNSAFE_KEY.search(_normalised(key)):
                raise EvidenceUnsafe(f'{path}: a secret-like or email-like fact name is refused')
            _check(item, f'{path}.{key}')
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check(item, path)
    elif isinstance(value, str):
        if _unsafe_text(value):
            raise EvidenceUnsafe(f'{path}: an email-like or credential-shaped value is refused')
    elif value is not None and not isinstance(value, (bool, int, float)):
        raise EvidenceUnsafe(f'{path}: only JSON scalars, lists and objects are recorded')


def git_sha():
    """The deployed commit: Render's RENDER_GIT_COMMIT, else `git rev-parse HEAD`, else 'unknown'."""
    value = os.environ.get('RENDER_GIT_COMMIT', '').strip().lower()
    if not _SHA.fullmatch(value):
        try:
            value = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=str(settings.BASE_DIR), capture_output=True, text=True,
                                   timeout=5, check=False).stdout.strip().lower()
        except (OSError, subprocess.SubprocessError):
            value = ''
    return value if _SHA.fullmatch(value) else 'unknown'


class Evidence:
    """`Evidence(path, provider)`; `step(name, status, **facts)`; `write() -> dict`.

    `mode` (provider mode, e.g. 'test' or 'sandbox') and `buyer` (an email, stored only as its sha256) are set by the
    command. Recording a step name again replaces it in place.
    """

    def __init__(self, path, provider, *, mode='unknown', buyer=None):
        self.path = Path(path)
        self.provider = provider
        self.mode = mode
        self.buyer_sha256 = sha256_email(buyer) if buyer else None
        self._steps = {}

    def set_buyer(self, email):
        self.buyer_sha256 = sha256_email(email)

    def step(self, name, status, /, **facts):
        if not isinstance(name, str) or not name:
            raise ValueError('A step needs a name.')
        if status not in STATUSES:
            raise ValueError(f'Unknown step status {status!r}.')
        _check(facts)
        self._steps[name] = {'name': name, 'status': status, 'observed_at': timezone.now().isoformat().replace('+00:00', 'Z'),
                             'facts': facts}

    @property
    def steps(self):
        return list(self._steps.values())

    def status_of(self, name):
        row = self._steps.get(name)
        return row['status'] if row else None

    @property
    def status(self):
        """`passed` only when there are steps and every one passed; else the first failed/needs_owner/not_observed."""
        states = [row['status'] for row in self._steps.values()]
        if not states:
            return 'not_observed'
        for state in ('failed', 'needs_owner', 'not_observed'):
            if state in states:
                return state
        return 'passed'

    def data(self):
        data = {'schema_version': SCHEMA_VERSION, 'generated_at': timezone.now().isoformat().replace('+00:00', 'Z'), 'git_sha': git_sha(),
                'provider': self.provider, 'mode': self.mode, 'buyer_sha256': self.buyer_sha256, 'status': self.status,
                'steps': self.steps,
                'scope': 'provider test/sandbox mode only; does not certify a live merchant, real devices, rights or a production release'}
        _check(data, 'evidence')
        return data

    def write(self):
        data = self.data()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + '.partial')
        temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        os.replace(temporary, self.path)
        return data


def error_facts(error):
    if isinstance(error, DomainError):
        return {'error_code': error.code}
    return {'error_code': 'unexpected_error', 'error_type': type(error).__name__}


def run_steps(evidence, steps, report=None):
    """Run `[(name, fn)]` in order. `fn()` returns the facts of a pass, or raises `StepOutcome` (needs_owner/failed).

    Any other exception records `failed` with its code or class name. After the first non-passed step, the rest are
    `not_observed`. Returns `evidence.status`.
    """
    stopped = False
    for name, fn in steps:
        if stopped:
            evidence.step(name, 'not_observed')
        else:
            try:
                facts = fn()
                if not isinstance(facts, dict) or not facts:
                    raise StepFailed(error_code='no_observed_facts')
                evidence.step(name, 'passed', **facts)
            except StepOutcome as outcome:
                try:
                    evidence.step(name, outcome.status, **outcome.facts)
                except EvidenceUnsafe:
                    evidence.step(name, 'failed', error_code='evidence_unsafe')
            except EvidenceUnsafe:
                evidence.step(name, 'failed', error_code='evidence_unsafe')
            except Exception as error:  # fail closed: record the code, never the message
                evidence.step(name, 'failed', **error_facts(error))
            stopped = evidence.status_of(name) != 'passed'
        if report:
            report(name, evidence.status_of(name))
    return evidence.status


def run_worker():
    """One bounded pass of the real outbox worker (the same `run_due_jobs` the maintenance job runs)."""
    from core.jobs import run_due_jobs
    return run_due_jobs(limit=25, max_seconds=20)


def wait_for(check, *, seconds, interval=10, tick=None):
    """Poll `check()` (after `tick()`, e.g. a worker pass) every `interval` seconds until it returns a truthy value or
    `seconds` elapse. Returns the value, or None on timeout; the caller records the timeout as `needs_owner`.
    `check` may raise `StepOutcome` to end the wait with a terminal failure."""
    deadline = _clock() + max(0, seconds)
    while True:
        if tick is not None:
            tick()
        found = check()
        if found:
            return found
        remaining = deadline - _clock()
        if remaining <= 0:
            return None
        _sleep(min(interval, remaining))
